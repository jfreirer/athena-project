"""Ingestion of a document version: read the file, extract its text, chunk it,
embed the chunks and replace the chunks of the previously indexed version.

Only the current version of a document is indexed: a job of an older version
(a newer one was uploaded meanwhile) is cancelled.
"""

import asyncio
import logging

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.storage import ObjectNotFound, StorageBackend
from app.modules.documents.models import (
    Document,
    DocumentVersion,
    DocumentVersionStatus,
)

from . import exclusions, jobs
from .embeddings import (
    Embedder,
    EmbeddingError,
    chunk_sections,
    description_chunks,
    processing_config,
)
from .extraction import ExtractionError, extract_sections, parser_version
from .models import Chunk, IngestionJob, IngestionJobStage, SourceType
from .store import SourceColumns, replace_chunks

logger = logging.getLogger(__name__)


class NothingToIndex(Exception):
    """The file has no extractable text (e.g. a scanned PDF without OCR)."""


async def process_document_job(
    db: AsyncSession, storage: StorageBackend, embedder: Embedder, job: IngestionJob
) -> None:
    try:
        await _ingest(db, storage, embedder, job)
    except EmbeddingError as exc:
        retried = await jobs.fail_job(db, job, str(exc), retryable=True)
        logger.warning(
            "Embedding failed for job %s (retry: %s): %s", job.ingestion_job_id, retried, exc
        )
    except (ExtractionError, NothingToIndex, ObjectNotFound) as exc:
        await jobs.fail_job(db, job, f"{type(exc).__name__}: {exc}", retryable=False)
        logger.warning("Document job %s failed: %s", job.ingestion_job_id, exc)
    except Exception as exc:
        logger.exception("Unexpected error in document job %s", job.ingestion_job_id)
        await jobs.fail_job(db, job, f"{type(exc).__name__}: {exc}", retryable=True)


async def _is_current(db: AsyncSession, job: IngestionJob) -> bool:
    current = (
        await db.execute(
            select(Document.current_version_id).where(Document.document_id == job.document_id)
        )
    ).scalar_one_or_none()
    return current == job.document_version_id


async def _is_excluded(db: AsyncSession, job: IngestionJob) -> bool:
    return await exclusions.is_excluded(
        db, project_id=job.project_id, task_id=job.task_id, document_id=job.document_id
    )


async def _ingest(
    db: AsyncSession, storage: StorageBackend, embedder: Embedder, job: IngestionJob
) -> None:
    if not await _is_current(db, job):
        await jobs.cancel_job(db, job.ingestion_job_id, "A newer version was uploaded")
        return
    if await _is_excluded(db, job):
        await jobs.cancel_job(db, job.ingestion_job_id, "Excluded from the index")
        return
    version = (
        await db.execute(
            select(DocumentVersion).where(
                DocumentVersion.document_version_id == job.document_version_id
            )
        )
    ).scalar_one()
    title, description = (
        await db.execute(
            select(Document.title, Document.description).where(
                Document.document_id == job.document_id
            )
        )
    ).one()
    version.status = DocumentVersionStatus.PROCESSING
    await db.commit()

    await jobs.set_stage(db, job, IngestionJobStage.EXTRACTING)
    content = b"".join([chunk async for chunk in storage.open(version.storage_key)])
    sections = await asyncio.to_thread(extract_sections, content, version.mime_type)

    await jobs.set_stage(db, job, IngestionJobStage.CHUNKING)
    text_chunks = chunk_sections(sections, title=title)
    if not text_chunks:
        raise NothingToIndex("The document has no extractable text")
    # What the user wrote about it comes first; it is not text of the file
    chunks = [*description_chunks(title, description), *text_chunks]

    await jobs.set_stage(db, job, IngestionJobStage.EMBEDDING)
    vectors = await embedder.embed_documents(
        [chunk.content for chunk in chunks], [title] * len(chunks)
    )

    # Final transaction: re-check (and lock) the document, swap its chunks
    document = (
        await db.execute(
            select(Document).where(Document.document_id == job.document_id).with_for_update()
        )
    ).scalar_one_or_none()
    if document is None or document.current_version_id != job.document_version_id:
        await db.rollback()
        await jobs.cancel_job(db, job.ingestion_job_id, "A newer version was uploaded")
        return
    if await _is_excluded(db, job):
        # Excluded while it was being processed
        await db.rollback()
        await jobs.cancel_job(db, job.ingestion_job_id, "Excluded from the index")
        return
    await replace_chunks(
        db,
        # All the chunks of the document: the previous version's and any partial ones
        delete_where=(Chunk.source_type == SourceType.DOCUMENT)
        & (Chunk.document_id == document.document_id),
        source=SourceColumns(
            organization_id=document.organization_id,
            source_type=SourceType.DOCUMENT,
            project_id=document.project_id,
            task_id=document.task_id,
            document_id=document.document_id,
            document_version_id=job.document_version_id,
        ),
        chunks=chunks,
        vectors=vectors,
        embedding_model=embedder.model_id,
    )
    document.indexed_version_id = job.document_version_id
    await db.execute(
        update(DocumentVersion)
        .where(DocumentVersion.document_version_id == job.document_version_id)
        .values(
            status=DocumentVersionStatus.INDEXED,
            indexed_at=func.now(),
            processing_config=processing_config(parser=parser_version(version.mime_type)),
        )
    )
    await jobs.complete_job(db, job.ingestion_job_id, commit=False)
    await db.commit()
    logger.info(
        "Indexed document %s version %s: %d chunks",
        document.document_id,
        job.document_version_id,
        len(chunks),
    )
