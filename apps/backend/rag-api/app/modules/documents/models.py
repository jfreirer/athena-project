"""Documents uploaded to an organization (optionally to one of its projects or tasks),
their versions and the folders that organize them.

The files live in the object storage (S3-compatible, see docs/rag/storage-plan.md);
the database only keeps their reference (``storage_key``) and metadata.
"""

import datetime
import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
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

MAX_TITLE_LENGTH = 255
MAX_FOLDER_NAME_LENGTH = 255


class DocumentScope(StrEnum):
    """Who the document belongs to, which decides who can see it:

    - organization: any member of the organization.
    - project: members of the project (and organization admins).
    - task: members of the task's project (and organization admins).

    Fixed once created: it is copied to the chunks and embeddings for filtering.
    """

    ORGANIZATION = "organization"
    PROJECT = "project"
    TASK = "task"


class DocumentVersionStatus(StrEnum):
    """Processing of a version: not_indexed -> pending -> processing -> indexed | failed.

    A version is uploaded ``not_indexed``: nothing is processed until an admin asks for it
    (Indexación screen), except new versions of a document that is already indexed.
    """

    NOT_INDEXED = "not_indexed"
    PENDING = "pending"
    PROCESSING = "processing"
    INDEXED = "indexed"
    FAILED = "failed"


class Folder(OrganizationScopedMixin, Base):
    """A folder of documents of the organization (``project_id`` null) or of a project.
    Folders nest through ``parent_id``. Task documents never go in folders.

    Deleting the project deletes its folders. The FK to the parent (and the one from
    documents) is NO ACTION, not RESTRICT: a folder with subfolders or documents
    cannot be deleted on its own, but the cascade from the project can delete the
    whole tree in one statement (NO ACTION is checked at the end of the statement).
    The service checks that the parent belongs to the same project.
    """

    __tablename__ = "folders"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_folders_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["parent_id", "organization_id"],
            ["rag.folders.folder_id", "rag.folders.organization_id"],
            name="fk_folders_parent_organization",
        ),
        UniqueConstraint("folder_id", "organization_id", name="uq_folders_folder_organization"),
        CheckConstraint("parent_id <> folder_id", name="ck_folders_not_own_parent"),
        CheckConstraint(
            f"length(name) BETWEEN 1 AND {MAX_FOLDER_NAME_LENGTH}", name="ck_folders_name"
        ),
        Index("ix_rag_folders_parent_id", "parent_id"),
        Index("ix_rag_folders_project_id", "project_id"),
        {"schema": RAG_SCHEMA},
    )

    folder_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    # Null: a folder of the organization
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Null: a top-level folder
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    name: Mapped[str] = mapped_column(String(MAX_FOLDER_NAME_LENGTH), nullable=False)
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_folders_created_by")
    updated_by: Mapped[uuid.UUID | None] = audit_user_column("fk_folders_updated_by")
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()


# Case-insensitive unique name among the folders with the same parent (NULLS NOT
# DISTINCT: also among the top-level folders of the organization or of a project)
Index(
    "uq_folders_parent_name",
    Folder.organization_id,
    Folder.project_id,
    Folder.parent_id,
    func.lower(Folder.name),
    unique=True,
    postgresql_nulls_not_distinct=True,
)


class Document(OrganizationScopedMixin, Base):
    """A document of the organization, of a project or of a task (see DocumentScope).

    Its file is in its versions: ``current_version_id`` is the latest uploaded and
    ``indexed_version_id`` the one searches use (they differ while a new version is
    being processed). Both FKs are deferred (use_alter) because versions reference
    their document too.

    Deleting the task or the project deletes its documents (and, through their
    versions, chunks and embeddings). The files are removed from the storage by the
    orphan collector.
    """

    __tablename__ = "documents"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_documents_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_documents_task_project",
            ondelete="CASCADE",
        ),
        # NO ACTION (see Folder): a folder with documents cannot be deleted on its own
        ForeignKeyConstraint(
            ["folder_id", "organization_id"],
            ["rag.folders.folder_id", "rag.folders.organization_id"],
            name="fk_documents_folder_organization",
        ),
        # SET NULL (column): only the reference is cleared, document_id stays
        ForeignKeyConstraint(
            ["current_version_id", "document_id"],
            ["rag.document_versions.document_version_id", "rag.document_versions.document_id"],
            name="fk_documents_current_version",
            ondelete="SET NULL (current_version_id)",
            use_alter=True,
        ),
        ForeignKeyConstraint(
            ["indexed_version_id", "document_id"],
            ["rag.document_versions.document_version_id", "rag.document_versions.document_id"],
            name="fk_documents_indexed_version",
            ondelete="SET NULL (indexed_version_id)",
            use_alter=True,
        ),
        UniqueConstraint(
            "document_id", "organization_id", name="uq_documents_document_organization"
        ),
        CheckConstraint(
            "(scope = 'organization' AND project_id IS NULL AND task_id IS NULL)"
            " OR (scope = 'project' AND project_id IS NOT NULL AND task_id IS NULL)"
            " OR (scope = 'task' AND project_id IS NOT NULL AND task_id IS NOT NULL)",
            name="ck_documents_scope_references",
        ),
        CheckConstraint("scope <> 'task' OR folder_id IS NULL", name="ck_documents_task_folder"),
        CheckConstraint(
            f"length(title) BETWEEN 1 AND {MAX_TITLE_LENGTH}", name="ck_documents_title"
        ),
        Index("ix_rag_documents_organization_scope", "organization_id", "scope"),
        Index("ix_rag_documents_project_id", "project_id"),
        Index("ix_rag_documents_task_id", "task_id"),
        Index("ix_rag_documents_folder_id", "folder_id"),
        {"schema": RAG_SCHEMA},
    )

    document_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    scope: Mapped[DocumentScope] = mapped_column(
        string_enum(DocumentScope, "ck_documents_scope"), nullable=False
    )
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Organization and project documents only. The service checks that the folder is
    # of the same project (or of the organization for organization documents)
    folder_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    title: Mapped[str] = mapped_column(String(MAX_TITLE_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    # Latest uploaded version (null only while the first one is being created)
    current_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Version whose chunks are in the index (null: not indexed yet)
    indexed_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_documents_created_by")
    updated_by: Mapped[uuid.UUID | None] = audit_user_column("fk_documents_updated_by")
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()


class DocumentVersion(OrganizationScopedMixin, Base):
    """An uploaded file of a document. Versions are kept (history); only the indexed
    one has chunks: when a new version is indexed, the chunks of the previous one
    are deleted in the same transaction.

    ``storage_key`` never contains the original file name (only kept in
    ``original_filename``). ``processing_config`` records how it was processed
    (chunk size, overlap, embedding model, parser) for traceability.
    """

    __tablename__ = "document_versions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["document_id", "organization_id"],
            ["rag.documents.document_id", "rag.documents.organization_id"],
            name="fk_document_versions_document_organization",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "document_id", "version_number", name="uq_document_versions_document_number"
        ),
        # Targets of composite FKs (documents, chunks, ingestion jobs)
        UniqueConstraint(
            "document_version_id", "document_id", name="uq_document_versions_version_document"
        ),
        UniqueConstraint(
            "document_version_id",
            "organization_id",
            name="uq_document_versions_version_organization",
        ),
        UniqueConstraint("storage_key", name="uq_document_versions_storage_key"),
        CheckConstraint("version_number > 0", name="ck_document_versions_number"),
        CheckConstraint("size_bytes >= 0", name="ck_document_versions_size"),
        CheckConstraint("checksum_sha256 ~ '^[0-9a-f]{64}$'", name="ck_document_versions_checksum"),
        {"schema": RAG_SCHEMA},
    )

    document_version_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # 1, 2, 3... per document
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    # orgs/{organization_id}/documents/{document_id}/versions/{document_version_id}
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    # Detected from the content, not the one sent by the browser
    mime_type: Mapped[str] = mapped_column(String(255), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Lowercase hex
    checksum_sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    status: Mapped[DocumentVersionStatus] = mapped_column(
        string_enum(DocumentVersionStatus, "ck_document_versions_status"),
        nullable=False,
        server_default=DocumentVersionStatus.NOT_INDEXED.value,
    )
    processing_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    indexed_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_document_versions_created_by")
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()
