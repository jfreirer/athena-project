"""Unified search index: chunks of text of any source (uploaded documents and core
entities), their embeddings, the processing queue and the sync cursors.

A chunk always points to its source with real FKs (CASCADE): deleting a document,
a project, a task or a comment deletes its chunks and embeddings without any sync
logic. ``project_id`` (null: organization content) is what search filters by to
apply the permissions inherited from the source.
"""

import datetime
import uuid
from enum import StrEnum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Computed,
    ForeignKeyConstraint,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import (
    RAG_SCHEMA,
    OrganizationScopedMixin,
    audit_user_column,
    created_at_column,
    string_enum,
    updated_at_column,
    uuid_pk,
)

# Dimension of the vector column: gemini-embedding-001 truncated (MRL) to 768.
# Changing it requires a migration and re-embedding everything.
EMBEDDING_DIMENSIONS = 768


class SourceType(StrEnum):
    """Where the text of a chunk comes from."""

    DOCUMENT = "document"  # an uploaded document (one of its versions)
    PROJECT = "project"  # name and description of a project
    TASK = "task"  # a work item: title, description and bug details
    COMMENT = "comment"  # a comment on a project or on a work item
    TASK_HISTORY = "task_history"  # readable summary of the events of a work item


class SyncedSourceType(StrEnum):
    """Sources of core synchronized by polling (one cursor each)."""

    PROJECT = "project"
    TASK = "task"
    COMMENT = "comment"
    TASK_HISTORY = "task_history"


class IngestionJobKind(StrEnum):
    INGEST = "ingest"  # extract, chunk and embed a document version
    REEMBED = "reembed"  # embed again existing chunks (new embedding model)
    SYNC = "sync"  # re-render and re-embed a core entity that changed


class IngestionJobStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class IngestionJobStage(StrEnum):
    EXTRACTING = "extracting"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"


# Columns required (and forbidden) by source type, shared by chunks and jobs.
# document: its document and version (project/task copied from the document scope)
# project: the project; task and task_history: the task (and its project);
# comment: the comment and its project (task copied from the comment, optional)
SOURCE_REFERENCES_CHECK = (
    "(source_type = 'document' AND document_id IS NOT NULL"
    " AND document_version_id IS NOT NULL AND comment_id IS NULL"
    " AND (task_id IS NULL OR project_id IS NOT NULL))"
    " OR (source_type = 'project' AND project_id IS NOT NULL AND task_id IS NULL"
    " AND comment_id IS NULL AND document_id IS NULL AND document_version_id IS NULL)"
    " OR (source_type IN ('task', 'task_history') AND project_id IS NOT NULL"
    " AND task_id IS NOT NULL AND comment_id IS NULL AND document_id IS NULL"
    " AND document_version_id IS NULL)"
    " OR (source_type = 'comment' AND project_id IS NOT NULL AND comment_id IS NOT NULL"
    " AND document_id IS NULL AND document_version_id IS NULL)"
)

# Id of the source, whatever its type (generated column)
SOURCE_KEY_EXPRESSION = (
    "CASE source_type"
    " WHEN 'document' THEN document_version_id"
    " WHEN 'project' THEN project_id"
    " WHEN 'task' THEN task_id"
    " WHEN 'task_history' THEN task_id"
    " WHEN 'comment' THEN comment_id"
    " END"
)


def _source_foreign_keys(table: str) -> list[ForeignKeyConstraint]:
    """FKs (CASCADE) from a chunk or a job to its source. NULL columns skip the FK
    (MATCH SIMPLE), so each row only enforces the ones of its source type."""
    return [
        ForeignKeyConstraint(
            ["document_version_id", "document_id"],
            ["rag.document_versions.document_version_id", "rag.document_versions.document_id"],
            name=f"fk_{table}_document_version",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["document_id", "organization_id"],
            ["rag.documents.document_id", "rag.documents.organization_id"],
            name=f"fk_{table}_document_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name=f"fk_{table}_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name=f"fk_{table}_task_project",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["comment_id", "organization_id"],
            ["core.comments.comment_id", "core.comments.organization_id"],
            name=f"fk_{table}_comment_organization",
            ondelete="CASCADE",
        ),
    ]


class Chunk(OrganizationScopedMixin, Base):
    """A fragment of text of a source, ready to be embedded.

    Only stable text goes in ``content`` (status, assignee, priority or dates are
    read from core at query time). ``content_hash`` avoids re-embedding when the
    rendered text did not change. Empty texts are never stored.
    """

    __tablename__ = "chunks"
    __table_args__ = (
        *_source_foreign_keys("chunks"),
        UniqueConstraint("source_type", "source_key", "chunk_index", name="uq_chunks_source_index"),
        # Target of the FK from chunk_embeddings
        UniqueConstraint("chunk_id", "organization_id", name="uq_chunks_chunk_organization"),
        CheckConstraint(SOURCE_REFERENCES_CHECK, name="ck_chunks_source_references"),
        CheckConstraint("chunk_index >= 0", name="ck_chunks_index"),
        CheckConstraint("token_count >= 0", name="ck_chunks_token_count"),
        CheckConstraint("length(content) > 0", name="ck_chunks_content"),
        CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name="ck_chunks_content_hash"),
        # Permission filter, and the cascades from core
        Index("ix_rag_chunks_organization_project", "organization_id", "project_id"),
        Index("ix_rag_chunks_document_id", "document_id"),
        Index("ix_rag_chunks_document_version_id", "document_version_id"),
        Index("ix_rag_chunks_project_id", "project_id"),
        Index("ix_rag_chunks_task_id", "task_id"),
        Index("ix_rag_chunks_comment_id", "comment_id"),
        # Full-text search (codes like ATH-12, error names...), next to the vectors
        Index("ix_rag_chunks_content_tsv", "content_tsv", postgresql_using="gin"),
        {"schema": RAG_SCHEMA},
    )

    chunk_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    source_type: Mapped[SourceType] = mapped_column(
        string_enum(SourceType, "ck_chunks_source_type"), nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    document_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Null: organization content (organization documents)
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    comment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Never null for a valid row (the source CHECK guarantees its column); nullable
    # so an invalid row fails with the CHECK, not with a NOT NULL error
    source_key: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), Computed(SOURCE_KEY_EXPRESSION, persisted=True), nullable=True
    )
    # Position of the chunk in its source (0, 1, 2...)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Lexemes of content (Spanish), for the full-text half of the search. Never loaded
    content_tsv: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('spanish', content)", persisted=True),
        nullable=True,
        deferred=True,
    )
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # SHA-256 (lowercase hex) of content
    content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    # Page, headings, offsets; for tasks: key (ATH-123) and task_type
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime.datetime] = created_at_column()


class ChunkEmbedding(OrganizationScopedMixin, Base):
    """The vector of a chunk for an embedding model.

    The filter columns of the chunk are copied here so the HNSW scan filters
    without joins. A chunk can have one vector per model (re-embedding with another
    model does not touch the chunks). Deleting the chunk deletes its vectors.
    """

    __tablename__ = "chunk_embeddings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["chunk_id", "organization_id"],
            ["rag.chunks.chunk_id", "rag.chunks.organization_id"],
            name="fk_chunk_embeddings_chunk_organization",
            ondelete="CASCADE",
        ),
        UniqueConstraint("chunk_id", "embedding_model", name="uq_chunk_embeddings_chunk_model"),
        Index(
            "ix_rag_chunk_embeddings_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("ix_rag_chunk_embeddings_organization_project", "organization_id", "project_id"),
        Index("ix_rag_chunk_embeddings_organization_source", "organization_id", "source_type"),
        {"schema": RAG_SCHEMA},
    )

    embedding_id: Mapped[uuid.UUID] = uuid_pk()
    chunk_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # organization_id comes from OrganizationScopedMixin
    # Copied from the chunk (immutable there)
    source_type: Mapped[SourceType] = mapped_column(
        string_enum(SourceType, "ck_chunk_embeddings_source_type"), nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    comment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # e.g. gemini-embedding-001@768 (everything that changes the vector)
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)
    # L2-normalized (truncated Gemini vectors are not)
    embedding: Mapped[Any] = mapped_column(Vector(EMBEDDING_DIMENSIONS), nullable=False)
    created_at: Mapped[datetime.datetime] = created_at_column()


class IngestionJob(OrganizationScopedMixin, Base):
    """A processing job of a source, queued in Postgres (workers take them with
    ``SELECT ... FOR UPDATE SKIP LOCKED``). Retries with backoff through
    ``attempts`` and ``run_after``; at most one active job per source and kind.
    Deleting the source deletes its jobs.
    """

    __tablename__ = "ingestion_jobs"
    __table_args__ = (
        *_source_foreign_keys("ingestion_jobs"),
        CheckConstraint(SOURCE_REFERENCES_CHECK, name="ck_ingestion_jobs_source_references"),
        CheckConstraint(
            "attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts",
            name="ck_ingestion_jobs_attempts",
        ),
        Index(
            "uq_ingestion_jobs_active_source",
            "source_type",
            "source_key",
            "kind",
            unique=True,
            postgresql_where=text("status IN ('pending', 'processing')"),
        ),
        Index(
            "ix_rag_ingestion_jobs_pending_run_after",
            "run_after",
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_rag_ingestion_jobs_document_version_id", "document_version_id"),
        Index("ix_rag_ingestion_jobs_document_id", "document_id"),
        Index("ix_rag_ingestion_jobs_project_id", "project_id"),
        Index("ix_rag_ingestion_jobs_task_id", "task_id"),
        Index("ix_rag_ingestion_jobs_comment_id", "comment_id"),
        {"schema": RAG_SCHEMA},
    )

    ingestion_job_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    source_type: Mapped[SourceType] = mapped_column(
        string_enum(SourceType, "ck_ingestion_jobs_source_type"), nullable=False
    )
    kind: Mapped[IngestionJobKind] = mapped_column(
        string_enum(IngestionJobKind, "ck_ingestion_jobs_kind"), nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    document_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    comment_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Never null for a valid row (the source CHECK guarantees its column); nullable
    # so an invalid row fails with the CHECK, not with a NOT NULL error
    source_key: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), Computed(SOURCE_KEY_EXPRESSION, persisted=True), nullable=True
    )
    status: Mapped[IngestionJobStatus] = mapped_column(
        string_enum(IngestionJobStatus, "ck_ingestion_jobs_status"),
        nullable=False,
        server_default=IngestionJobStatus.PENDING.value,
    )
    stage: Mapped[IngestionJobStage | None] = mapped_column(
        string_enum(IngestionJobStage, "ck_ingestion_jobs_stage")
    )
    attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"))
    max_attempts: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("3")
    )
    # Not taken before this moment (backoff between retries)
    run_after: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    # Lease of the worker processing it (expired leases are taken again)
    locked_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(String(100))
    started_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    finished_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    # Null for jobs created by the system (sync, backfill)
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_ingestion_jobs_created_by")
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()


class SyncCursor(Base):
    """How far the polling of a core source has gone. Not tenant-scoped: one worker
    goes through every organization. Ordered by (timestamp, id)."""

    __tablename__ = "sync_cursors"
    __table_args__ = {"schema": RAG_SCHEMA}

    source_type: Mapped[SyncedSourceType] = mapped_column(
        string_enum(SyncedSourceType, "ck_sync_cursors_source_type"), primary_key=True
    )
    # Null: never synchronized (backfill from the start)
    last_seen_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    last_seen_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_at: Mapped[datetime.datetime] = updated_at_column()


class ExclusionScope(StrEnum):
    """What an exclusion covers. A project exclusion covers everything inside the project
    (its own text, tasks, history, comments and documents); a task exclusion covers the task,
    its history, its comments and its documents."""

    PROJECT = "project"
    TASK = "task"
    COMMENT = "comment"
    DOCUMENT = "document"


class IndexExclusion(OrganizationScopedMixin, Base):
    """Content an organization admin chose to keep out of the index (and so out of search and
    of the assistant). Excluded sources are not indexed and their chunks are removed.

    ``source_id`` is the id of the project, task, comment or document, depending on
    ``scope``. It has no FK (it points to different tables): if the source is deleted the
    row is simply left over and harmless.
    """

    __tablename__ = "index_exclusions"
    __table_args__ = (
        UniqueConstraint("scope", "source_id", name="uq_index_exclusions_scope_source"),
        {"schema": RAG_SCHEMA},
    )

    exclusion_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    scope: Mapped[ExclusionScope] = mapped_column(
        string_enum(ExclusionScope, "ck_index_exclusions_scope"), nullable=False
    )
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_index_exclusions_created_by")
    created_at: Mapped[datetime.datetime] = created_at_column()
