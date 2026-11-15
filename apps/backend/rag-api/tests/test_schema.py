"""Database guarantees of the rag schema: scope and source checks, cascades from
core, tenant restrictions, uniqueness rules and the vector index."""

import hashlib
import math
import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.modules.documents.models import (
    Document,
    DocumentScope,
    DocumentVersion,
    Folder,
)
from app.modules.indexing.models import (
    EMBEDDING_DIMENSIONS,
    Chunk,
    ChunkEmbedding,
    IngestionJob,
    IngestionJobKind,
    IngestionJobStatus,
    SourceType,
    SyncCursor,
)
from tests.helpers import create_project, create_task

MODEL = "gemini-embedding-001@768"


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def unit_vector(position: int) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[position] = 1.0
    return vector


async def expect_integrity_error(db, constraint: str) -> None:
    with pytest.raises(IntegrityError) as error:
        await db.flush()
    assert constraint in str(error.value)
    await db.rollback()


async def add_document(
    db,
    core,
    *,
    scope: DocumentScope = DocumentScope.PROJECT,
    project_id=None,
    task_id=None,
    folder_id=None,
) -> tuple[Document, DocumentVersion]:
    """A document with one version, set as its current version."""
    if scope is not DocumentScope.ORGANIZATION:
        project_id = project_id or core.project_id
    if scope is DocumentScope.TASK:
        task_id = task_id or core.task_id
    document = Document(
        organization_id=core.organization_id,
        scope=scope,
        project_id=project_id,
        task_id=task_id,
        folder_id=folder_id,
        title="Vacation policy",
        created_by=core.user_id,
    )
    db.add(document)
    await db.flush()
    version_id = uuid.uuid4()
    version = DocumentVersion(
        document_version_id=version_id,
        organization_id=core.organization_id,
        document_id=document.document_id,
        version_number=1,
        storage_key=f"orgs/{core.organization_id}/documents/{document.document_id}/versions/{version_id}",
        original_filename="policy.pdf",
        mime_type="application/pdf",
        size_bytes=1024,
        checksum_sha256=sha256("file"),
        created_by=core.user_id,
    )
    db.add(version)
    await db.flush()
    document.current_version_id = version.document_version_id
    await db.flush()
    return document, version


def document_chunk(core, document: Document, version: DocumentVersion, index: int = 0) -> Chunk:
    return Chunk(
        organization_id=core.organization_id,
        source_type=SourceType.DOCUMENT,
        document_id=document.document_id,
        document_version_id=version.document_version_id,
        project_id=document.project_id,
        task_id=document.task_id,
        chunk_index=index,
        content=f"Fragment {index}",
        token_count=2,
        content_hash=sha256(f"Fragment {index}"),
    )


def embedding_of(chunk: Chunk, position: int = 0) -> ChunkEmbedding:
    return ChunkEmbedding(
        chunk_id=chunk.chunk_id,
        organization_id=chunk.organization_id,
        source_type=chunk.source_type,
        project_id=chunk.project_id,
        task_id=chunk.task_id,
        document_id=chunk.document_id,
        comment_id=chunk.comment_id,
        embedding_model=MODEL,
        embedding=unit_vector(position),
    )


async def count(db, table: str) -> int:
    return (await db.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one()


# MIGRATION


async def test_sync_cursors_seeded(db):
    cursors = (await db.execute(select(SyncCursor.source_type))).scalars().all()
    assert sorted(cursors) == ["comment", "project", "task", "task_history"]


# DOCUMENTS


@pytest.mark.parametrize(
    ("scope", "with_project", "with_task"),
    [
        (DocumentScope.ORGANIZATION, True, False),
        (DocumentScope.PROJECT, False, False),
        (DocumentScope.PROJECT, True, True),
        (DocumentScope.TASK, True, False),
    ],
)
async def test_document_scope_must_match_its_references(db, core, scope, with_project, with_task):
    db.add(
        Document(
            organization_id=core.organization_id,
            scope=scope,
            project_id=core.project_id if with_project else None,
            task_id=core.task_id if with_task else None,
            title="Doc",
        )
    )
    await expect_integrity_error(db, "ck_documents_scope_references")


async def test_task_documents_cannot_be_in_folders(db, core):
    folder = Folder(organization_id=core.organization_id, project_id=core.project_id, name="Specs")
    db.add(folder)
    await db.flush()
    db.add(
        Document(
            organization_id=core.organization_id,
            scope=DocumentScope.TASK,
            project_id=core.project_id,
            task_id=core.task_id,
            folder_id=folder.folder_id,
            title="Doc",
        )
    )
    await expect_integrity_error(db, "ck_documents_task_folder")


async def test_document_task_must_belong_to_its_project(db, core):
    other_project = await create_project(db, core.organization_id, key="OTR")
    db.add(
        Document(
            organization_id=core.organization_id,
            scope=DocumentScope.TASK,
            project_id=other_project,
            task_id=core.task_id,
            title="Doc",
        )
    )
    await expect_integrity_error(db, "fk_documents_task_project")


async def test_document_project_must_belong_to_its_organization(db, core):
    other_organization = await db.execute(
        text("INSERT INTO core.organizations (name) VALUES ('Other') RETURNING organization_id")
    )
    db.add(
        Document(
            organization_id=other_organization.scalar_one(),
            scope=DocumentScope.PROJECT,
            project_id=core.project_id,
            title="Doc",
        )
    )
    await expect_integrity_error(db, "fk_documents_project_organization")


async def test_version_numbers_are_unique_per_document(db, core):
    document, version = await add_document(db, core)
    db.add(
        DocumentVersion(
            organization_id=core.organization_id,
            document_id=document.document_id,
            version_number=1,
            storage_key="another-key",
            original_filename="policy.pdf",
            mime_type="application/pdf",
            size_bytes=1,
            checksum_sha256=sha256("other"),
        )
    )
    await expect_integrity_error(db, "uq_document_versions_document_number")


async def test_current_version_must_be_of_the_same_document(db, core):
    first, first_version = await add_document(db, core)
    second, _ = await add_document(db, core)
    second.current_version_id = first_version.document_version_id
    await expect_integrity_error(db, "fk_documents_current_version")


async def test_deleting_the_current_version_clears_only_the_reference(db, core):
    document, version = await add_document(db, core)
    await db.commit()
    await db.execute(
        text("DELETE FROM rag.document_versions WHERE document_version_id = :id"),
        {"id": version.document_version_id},
    )
    await db.commit()
    row = (
        await db.execute(
            text("SELECT document_id, current_version_id FROM rag.documents")
        )
    ).one()
    assert row.document_id == document.document_id
    assert row.current_version_id is None


async def test_checksum_must_be_lowercase_hex_sha256(db, core):
    document, version = await add_document(db, core)
    version.checksum_sha256 = "X" * 64
    await expect_integrity_error(db, "ck_document_versions_checksum")


# FOLDERS


async def test_folder_names_are_unique_per_parent_case_insensitive(db, core):
    db.add(Folder(organization_id=core.organization_id, name="Policies"))
    await db.flush()
    db.add(Folder(organization_id=core.organization_id, name="POLICIES"))
    await expect_integrity_error(db, "uq_folders_parent_name")


async def test_same_folder_name_allowed_in_another_project(db, core):
    other_project = await create_project(db, core.organization_id, key="OTR")
    db.add(Folder(organization_id=core.organization_id, project_id=core.project_id, name="Specs"))
    db.add(Folder(organization_id=core.organization_id, project_id=other_project, name="Specs"))
    db.add(Folder(organization_id=core.organization_id, name="Specs"))
    await db.flush()


async def test_folder_with_documents_cannot_be_deleted_alone(db, core):
    folder = Folder(organization_id=core.organization_id, project_id=core.project_id, name="Specs")
    db.add(folder)
    await db.flush()
    await add_document(db, core, folder_id=folder.folder_id)
    await db.commit()
    with pytest.raises(IntegrityError, match="fk_documents_folder_organization"):
        await db.execute(
            text("DELETE FROM rag.folders WHERE folder_id = :id"), {"id": folder.folder_id}
        )
    await db.rollback()


# CHUNKS AND JOBS


@pytest.mark.parametrize(
    "fields",
    [
        {"source_type": SourceType.DOCUMENT},  # without document
        {"source_type": SourceType.PROJECT},  # without project
        {"source_type": SourceType.TASK, "project": True},  # without task
        {"source_type": SourceType.COMMENT, "project": True},  # without comment
        {"source_type": SourceType.PROJECT, "project": True, "task": True},  # extra task
        {"source_type": SourceType.TASK_HISTORY, "project": True, "task": True, "comment": True},
    ],
)
async def test_chunk_source_must_match_its_references(db, core, fields):
    db.add(
        Chunk(
            organization_id=core.organization_id,
            source_type=fields["source_type"],
            project_id=core.project_id if fields.get("project") else None,
            task_id=core.task_id if fields.get("task") else None,
            comment_id=core.comment_id if fields.get("comment") else None,
            chunk_index=0,
            content="Text",
            token_count=1,
            content_hash=sha256("Text"),
        )
    )
    await expect_integrity_error(db, "ck_chunks_source_references")


async def test_chunk_source_key_is_the_id_of_the_source(db, core):
    document, version = await add_document(db, core)
    chunks = [
        document_chunk(core, document, version),
        Chunk(
            organization_id=core.organization_id,
            source_type=SourceType.COMMENT,
            project_id=core.project_id,
            task_id=core.task_id,
            comment_id=core.comment_id,
            chunk_index=0,
            content="A comment",
            token_count=2,
            content_hash=sha256("A comment"),
        ),
        Chunk(
            organization_id=core.organization_id,
            source_type=SourceType.TASK_HISTORY,
            project_id=core.project_id,
            task_id=core.task_id,
            chunk_index=0,
            content="History",
            token_count=1,
            content_hash=sha256("History"),
        ),
    ]
    db.add_all(chunks)
    await db.flush()
    for chunk in chunks:
        await db.refresh(chunk)
    assert [chunk.source_key for chunk in chunks] == [
        version.document_version_id,
        core.comment_id,
        core.task_id,
    ]


async def test_chunk_indexes_are_unique_per_source(db, core):
    document, version = await add_document(db, core)
    db.add(document_chunk(core, document, version))
    await db.flush()
    db.add(document_chunk(core, document, version))
    await expect_integrity_error(db, "uq_chunks_source_index")


async def test_empty_chunks_are_rejected(db, core):
    document, version = await add_document(db, core)
    chunk = document_chunk(core, document, version)
    chunk.content = ""
    db.add(chunk)
    await expect_integrity_error(db, "ck_chunks_content")


async def test_one_vector_per_chunk_and_model(db, core):
    document, version = await add_document(db, core)
    chunk = document_chunk(core, document, version)
    db.add(chunk)
    await db.flush()
    db.add(embedding_of(chunk))
    await db.flush()
    db.add(embedding_of(chunk, position=1))
    await expect_integrity_error(db, "uq_chunk_embeddings_chunk_model")


async def test_vector_dimension_is_enforced(db, core):
    document, version = await add_document(db, core)
    chunk = document_chunk(core, document, version)
    db.add(chunk)
    await db.flush()
    embedding = embedding_of(chunk)
    embedding.embedding = [1.0, 0.0]
    db.add(embedding)
    with pytest.raises(Exception, match="768"):
        await db.flush()
    await db.rollback()


def job(core, **fields) -> IngestionJob:
    return IngestionJob(
        organization_id=core.organization_id,
        source_type=SourceType.TASK,
        kind=IngestionJobKind.SYNC,
        project_id=core.project_id,
        task_id=core.task_id,
        **fields,
    )


async def test_one_active_job_per_source_and_kind(db, core):
    db.add(job(core))
    await db.flush()
    db.add(job(core))
    await expect_integrity_error(db, "uq_ingestion_jobs_active_source")


async def test_finished_jobs_do_not_block_new_ones(db, core):
    db.add(job(core, status=IngestionJobStatus.SUCCEEDED))
    db.add(job(core, status=IngestionJobStatus.FAILED, attempts=3))
    db.add(job(core))
    await db.flush()


async def test_job_attempts_cannot_exceed_the_maximum(db, core):
    db.add(job(core, attempts=4, max_attempts=3))
    await expect_integrity_error(db, "ck_ingestion_jobs_attempts")


# CASCADES FROM CORE AND TENANT RESTRICTIONS


async def index_everything(db, core) -> None:
    """A task document, a comment and the task itself, indexed, plus pending jobs."""
    document, version = await add_document(db, core, scope=DocumentScope.TASK)
    chunks = [
        document_chunk(core, document, version),
        Chunk(
            organization_id=core.organization_id,
            source_type=SourceType.TASK,
            project_id=core.project_id,
            task_id=core.task_id,
            chunk_index=0,
            content="ATH-1 · task · A task",
            token_count=5,
            content_hash=sha256("task"),
        ),
        Chunk(
            organization_id=core.organization_id,
            source_type=SourceType.COMMENT,
            project_id=core.project_id,
            task_id=core.task_id,
            comment_id=core.comment_id,
            chunk_index=0,
            content="A comment",
            token_count=2,
            content_hash=sha256("comment"),
        ),
    ]
    db.add_all(chunks)
    await db.flush()
    db.add_all(embedding_of(chunk, position) for position, chunk in enumerate(chunks))
    db.add(job(core))
    db.add(
        IngestionJob(
            organization_id=core.organization_id,
            source_type=SourceType.DOCUMENT,
            kind=IngestionJobKind.INGEST,
            document_id=document.document_id,
            document_version_id=version.document_version_id,
            project_id=core.project_id,
            task_id=core.task_id,
        )
    )
    await db.commit()


async def test_deleting_a_comment_deletes_its_chunks(db, core):
    await index_everything(db, core)
    await db.execute(text("DELETE FROM core.comments"))
    await db.commit()
    assert await count(db, "rag.chunks") == 2
    assert await count(db, "rag.chunk_embeddings") == 2


async def test_deleting_a_task_deletes_its_documents_chunks_and_jobs(db, core):
    await index_everything(db, core)
    await db.execute(text("DELETE FROM core.tasks"))
    await db.commit()
    for table in (
        "rag.documents",
        "rag.document_versions",
        "rag.chunks",
        "rag.chunk_embeddings",
        "rag.ingestion_jobs",
    ):
        assert await count(db, table) == 0, table


async def test_deleting_a_project_deletes_its_folder_tree_and_documents(db, core):
    parent = Folder(organization_id=core.organization_id, project_id=core.project_id, name="A")
    db.add(parent)
    await db.flush()
    child = Folder(
        organization_id=core.organization_id,
        project_id=core.project_id,
        parent_id=parent.folder_id,
        name="B",
    )
    db.add(child)
    await db.flush()
    await add_document(db, core, folder_id=child.folder_id)
    await db.commit()

    await db.execute(text("DELETE FROM core.projects"))
    await db.commit()
    assert await count(db, "rag.folders") == 0
    assert await count(db, "rag.documents") == 0


async def test_organization_documents_survive_project_deletion(db, core):
    await add_document(db, core, scope=DocumentScope.ORGANIZATION)
    await db.commit()
    await db.execute(text("DELETE FROM core.projects"))
    await db.commit()
    assert await count(db, "rag.documents") == 1


async def test_organization_with_documents_cannot_be_deleted(db, core):
    await add_document(db, core, scope=DocumentScope.ORGANIZATION)
    await db.execute(text("DELETE FROM core.comments"))
    await db.execute(text("DELETE FROM core.projects"))
    await db.commit()
    with pytest.raises(IntegrityError, match='table "documents"'):
        await db.execute(text("DELETE FROM core.organizations"))
    await db.rollback()


async def test_chunk_of_a_comment_must_be_in_its_organization(db, core):
    other_organization = (
        await db.execute(
            text("INSERT INTO core.organizations (name) VALUES ('Other') RETURNING organization_id")
        )
    ).scalar_one()
    other_project = await create_project(db, other_organization, key="OTR")
    db.add(
        Chunk(
            organization_id=other_organization,
            source_type=SourceType.COMMENT,
            project_id=other_project,
            comment_id=core.comment_id,
            chunk_index=0,
            content="Leaked",
            token_count=1,
            content_hash=sha256("Leaked"),
        )
    )
    await expect_integrity_error(db, "fk_chunks_comment_organization")


# VECTOR SEARCH


async def test_filtered_knn_search_uses_the_hnsw_index(db, core):
    other_project = await create_project(db, core.organization_id, key="OTR")
    other_task = await create_task(db, core.organization_id, other_project)
    chunks = []
    for position in range(20):
        project_id, task_id = (
            (core.project_id, core.task_id) if position % 2 else (other_project, other_task)
        )
        chunks.append(
            Chunk(
                organization_id=core.organization_id,
                source_type=SourceType.TASK,
                project_id=project_id,
                task_id=task_id,
                chunk_index=position,
                content=f"Chunk {position}",
                token_count=2,
                content_hash=sha256(f"Chunk {position}"),
            )
        )
    db.add_all(chunks)
    await db.flush()
    db.add_all(embedding_of(chunk, position) for position, chunk in enumerate(chunks))
    await db.commit()

    query = text(
        "SELECT chunk_id, embedding <=> CAST(:query AS vector) AS distance "
        "FROM rag.chunk_embeddings "
        "WHERE organization_id = :organization_id "
        "AND (project_id IS NULL OR project_id = ANY(:project_ids)) "
        "AND embedding_model = :model "
        "ORDER BY embedding <=> CAST(:query AS vector) LIMIT 5"
    )
    params = {
        "query": str(unit_vector(3)),
        "organization_id": core.organization_id,
        "project_ids": [core.project_id],
        "model": MODEL,
    }

    # Few rows: discourage the alternatives so the plan shows that the HNSW index
    # can serve the filtered query (in production the planner picks it by cost)
    for setting in ("enable_seqscan", "enable_bitmapscan", "enable_sort"):
        await db.execute(text(f"SET LOCAL {setting} = off"))
    plan = "\n".join(
        (await db.execute(text(f"EXPLAIN {query.text}"), params)).scalars().all()
    )
    assert "ix_rag_chunk_embeddings_embedding_hnsw" in plan

    # Only chunks of accessible projects, the most similar first (vectors are unit)
    allowed = {chunk.chunk_id for chunk in chunks if chunk.project_id == core.project_id}
    closest = chunks[3].chunk_id
    rows = (await db.execute(query, params)).all()
    await db.rollback()
    assert rows and {row.chunk_id for row in rows} <= allowed
    assert rows[0].chunk_id == closest
    assert math.isclose(rows[0].distance, 0.0, abs_tol=1e-6)
