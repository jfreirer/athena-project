"""Content kept out of the index by an organization admin (rag.index_exclusions).

A project exclusion covers everything inside the project and a task exclusion covers the
task, its history, its comments and its documents. The workers check it before indexing
(``is_excluded``) and excluding something removes what was already indexed
(``purge_chunks``), so excluded content never reaches search or the assistant.
"""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement, and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import Document

from .models import (
    Chunk,
    ExclusionScope,
    IndexExclusion,
    IngestionJob,
    IngestionJobStatus,
)


def covering_scopes(
    *,
    project_id: uuid.UUID | None,
    task_id: uuid.UUID | None,
    comment_id: uuid.UUID | None,
    document_id: uuid.UUID | None,
) -> list[tuple[ExclusionScope, uuid.UUID]]:
    """The exclusions that would cover a source, from the narrowest to the widest."""
    scopes: list[tuple[ExclusionScope, uuid.UUID]] = []
    if comment_id is not None:
        scopes.append((ExclusionScope.COMMENT, comment_id))
    if document_id is not None:
        scopes.append((ExclusionScope.DOCUMENT, document_id))
    if task_id is not None:
        scopes.append((ExclusionScope.TASK, task_id))
    if project_id is not None:
        scopes.append((ExclusionScope.PROJECT, project_id))
    return scopes


async def is_excluded(
    db: AsyncSession,
    *,
    project_id: uuid.UUID | None = None,
    task_id: uuid.UUID | None = None,
    comment_id: uuid.UUID | None = None,
    document_id: uuid.UUID | None = None,
) -> bool:
    scopes = covering_scopes(
        project_id=project_id, task_id=task_id, comment_id=comment_id, document_id=document_id
    )
    if not scopes:
        return False
    found = await db.execute(
        select(IndexExclusion.exclusion_id)
        .where(
            or_(
                *(
                    and_(IndexExclusion.scope == scope, IndexExclusion.source_id == source_id)
                    for scope, source_id in scopes
                )
            )
        )
        .limit(1)
    )
    return found.first() is not None


def _chunk_scope(scope: ExclusionScope, source_id: uuid.UUID) -> ColumnElement[bool]:
    """Chunks covered by an exclusion. The columns of a chunk are copied from its source, so
    a task exclusion also matches its comments and documents (they carry ``task_id``)."""
    column = {
        ExclusionScope.PROJECT: Chunk.project_id,
        ExclusionScope.TASK: Chunk.task_id,
        ExclusionScope.COMMENT: Chunk.comment_id,
        ExclusionScope.DOCUMENT: Chunk.document_id,
    }[scope]
    return column == source_id


def _job_scope(scope: ExclusionScope, source_id: uuid.UUID) -> ColumnElement[bool]:
    column = {
        ExclusionScope.PROJECT: IngestionJob.project_id,
        ExclusionScope.TASK: IngestionJob.task_id,
        ExclusionScope.COMMENT: IngestionJob.comment_id,
        ExclusionScope.DOCUMENT: IngestionJob.document_id,
    }[scope]
    return column == source_id


async def purge(db: AsyncSession, scope: ExclusionScope, source_id: uuid.UUID) -> None:
    """Removes what is indexed under an exclusion and cancels its queued jobs. Does not commit.
    The embeddings go with their chunks (CASCADE)."""
    await db.execute(delete(Chunk).where(_chunk_scope(scope, source_id)))
    await db.execute(
        update(IngestionJob)
        .where(
            _job_scope(scope, source_id),
            IngestionJob.status == IngestionJobStatus.PENDING,
        )
        .values(
            status=IngestionJobStatus.CANCELLED,
            last_error="Excluded from the index",
            finished_at=func.now(),
        )
    )


async def excluded_documents(db: AsyncSession, documents: Sequence[Document]) -> set[uuid.UUID]:
    """Ids of the documents (of one organization) that an exclusion covers: the document
    itself, its task or its project."""
    if not documents:
        return set()
    ids = {
        source_id
        for document in documents
        for source_id in (document.document_id, document.task_id, document.project_id)
        if source_id is not None
    }
    rows = await db.execute(
        select(IndexExclusion.scope, IndexExclusion.source_id).where(
            IndexExclusion.source_id.in_(ids),
            IndexExclusion.scope.in_(
                [ExclusionScope.DOCUMENT, ExclusionScope.TASK, ExclusionScope.PROJECT]
            ),
        )
    )
    excluded = {(scope, source_id) for scope, source_id in rows}
    return {
        document.document_id
        for document in documents
        if (ExclusionScope.DOCUMENT, document.document_id) in excluded
        or (document.task_id is not None and (ExclusionScope.TASK, document.task_id) in excluded)
        or (
            document.project_id is not None
            and (ExclusionScope.PROJECT, document.project_id) in excluded
        )
    }
