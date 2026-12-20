"""create rag schema

First migration of rag-api (its own chain, version table rag.alembic_version).
Requires core migrated by domain-api up to f4dfa08be1ff at least: the rag tables
have FKs to core.organizations, users, projects, tasks and comments.

- Extension vector (pgvector) and schema rag (both idempotent).
- rag.folders: folders of documents of the organization or of a project, nested
  through parent_id. Case-insensitive unique name per parent.
- rag.documents: a document with a scope (organization, project or task) checked
  by ck_documents_scope_references. current_version_id and indexed_version_id point
  to its versions (FKs added after rag.document_versions exists).
- rag.document_versions: uploaded files (reference to the object storage, checksum,
  mime type, size) and their processing status.
- rag.chunks: unified index of text fragments of any source (document, project,
  task, comment, task_history), with real CASCADE FKs to the source and
  ck_chunks_source_references fixing which columns each source uses. source_key is
  a generated column with the id of the source.
- rag.chunk_embeddings: vector(768) per chunk and embedding model, with the filter
  columns copied from the chunk and an HNSW index (cosine).
- rag.ingestion_jobs: processing queue in Postgres, at most one active job per
  source and kind.
- rag.sync_cursors: polling progress per core source (seeded with one empty row
  per source).

Deleting a project, a task or a comment in core deletes its documents, chunks,
embeddings and jobs (CASCADE). Deleting an organization with rag rows is
restricted.

Downgrade drops the tables (data is lost). The schema rag (which holds the
version table) and the extension vector are kept.

Revision ID: a134f587e17a
Revises:
Create Date: 2026-10-18 01:47:37.675607

"""
from typing import Sequence, Union

from alembic import op
import pgvector.sqlalchemy
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'a134f587e17a'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE SCHEMA IF NOT EXISTS rag")

    op.create_table('sync_cursors',
    sa.Column('source_type', sa.Enum('project', 'task', 'comment', 'task_history', name='ck_sync_cursors_source_type', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('last_seen_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('last_seen_id', sa.UUID(), nullable=True),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.PrimaryKeyConstraint('source_type'),
    schema='rag'
    )
    op.create_table('folders',
    sa.Column('folder_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('parent_id', sa.UUID(), nullable=True),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('updated_by', sa.UUID(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('length(name) BETWEEN 1 AND 255', name='ck_folders_name'),
    sa.CheckConstraint('parent_id <> folder_id', name='ck_folders_not_own_parent'),
    sa.ForeignKeyConstraint(['created_by'], ['core.users.user_id'], name='fk_folders_created_by', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['parent_id', 'organization_id'], ['rag.folders.folder_id', 'rag.folders.organization_id'], name='fk_folders_parent_organization'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_folders_project_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['updated_by'], ['core.users.user_id'], name='fk_folders_updated_by', ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('folder_id'),
    sa.UniqueConstraint('folder_id', 'organization_id', name='uq_folders_folder_organization'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_folders_created_by'), 'folders', ['created_by'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_folders_organization_id'), 'folders', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_folders_parent_id', 'folders', ['parent_id'], unique=False, schema='rag')
    op.create_index('ix_rag_folders_project_id', 'folders', ['project_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_folders_updated_by'), 'folders', ['updated_by'], unique=False, schema='rag')
    op.create_index('uq_folders_parent_name', 'folders', ['organization_id', 'project_id', 'parent_id', sa.literal_column('lower(name)')], unique=True, schema='rag', postgresql_nulls_not_distinct=True)
    op.create_table('documents',
    sa.Column('document_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('scope', sa.Enum('organization', 'project', 'task', name='ck_documents_scope', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('task_id', sa.UUID(), nullable=True),
    sa.Column('folder_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('current_version_id', sa.UUID(), nullable=True),
    sa.Column('indexed_version_id', sa.UUID(), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('updated_by', sa.UUID(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(scope = 'organization' AND project_id IS NULL AND task_id IS NULL) OR (scope = 'project' AND project_id IS NOT NULL AND task_id IS NULL) OR (scope = 'task' AND project_id IS NOT NULL AND task_id IS NOT NULL)", name='ck_documents_scope_references'),
    sa.CheckConstraint("scope <> 'task' OR folder_id IS NULL", name='ck_documents_task_folder'),
    sa.CheckConstraint('length(title) BETWEEN 1 AND 255', name='ck_documents_title'),
    sa.ForeignKeyConstraint(['created_by'], ['core.users.user_id'], name='fk_documents_created_by', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['folder_id', 'organization_id'], ['rag.folders.folder_id', 'rag.folders.organization_id'], name='fk_documents_folder_organization'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_documents_project_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id', 'project_id'], ['core.tasks.task_id', 'core.tasks.project_id'], name='fk_documents_task_project', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['updated_by'], ['core.users.user_id'], name='fk_documents_updated_by', ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('document_id'),
    sa.UniqueConstraint('document_id', 'organization_id', name='uq_documents_document_organization'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_documents_created_by'), 'documents', ['created_by'], unique=False, schema='rag')
    op.create_index('ix_rag_documents_folder_id', 'documents', ['folder_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_documents_organization_id'), 'documents', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_documents_organization_scope', 'documents', ['organization_id', 'scope'], unique=False, schema='rag')
    op.create_index('ix_rag_documents_project_id', 'documents', ['project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_documents_task_id', 'documents', ['task_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_documents_updated_by'), 'documents', ['updated_by'], unique=False, schema='rag')
    op.create_table('document_versions',
    sa.Column('document_version_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('document_id', sa.UUID(), nullable=False),
    sa.Column('version_number', sa.Integer(), nullable=False),
    sa.Column('storage_key', sa.String(length=1024), nullable=False),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('mime_type', sa.String(length=255), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('checksum_sha256', sa.CHAR(length=64), nullable=False),
    sa.Column('status', sa.Enum('pending', 'processing', 'indexed', 'failed', name='ck_document_versions_status', native_enum=False, create_constraint=True, length=20), server_default='pending', nullable=False),
    sa.Column('processing_config', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('indexed_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("checksum_sha256 ~ '^[0-9a-f]{64}$'", name='ck_document_versions_checksum'),
    sa.CheckConstraint('size_bytes >= 0', name='ck_document_versions_size'),
    sa.CheckConstraint('version_number > 0', name='ck_document_versions_number'),
    sa.ForeignKeyConstraint(['created_by'], ['core.users.user_id'], name='fk_document_versions_created_by', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['document_id', 'organization_id'], ['rag.documents.document_id', 'rag.documents.organization_id'], name='fk_document_versions_document_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('document_version_id'),
    sa.UniqueConstraint('document_id', 'version_number', name='uq_document_versions_document_number'),
    sa.UniqueConstraint('document_version_id', 'document_id', name='uq_document_versions_version_document'),
    sa.UniqueConstraint('document_version_id', 'organization_id', name='uq_document_versions_version_organization'),
    sa.UniqueConstraint('storage_key', name='uq_document_versions_storage_key'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_document_versions_created_by'), 'document_versions', ['created_by'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_document_versions_organization_id'), 'document_versions', ['organization_id'], unique=False, schema='rag')
    # documents <-> document_versions reference each other: these FKs go after both
    # tables exist. SET NULL (column): only the reference is cleared
    op.create_foreign_key('fk_documents_current_version', 'documents', 'document_versions', ['current_version_id', 'document_id'], ['document_version_id', 'document_id'], source_schema='rag', referent_schema='rag', ondelete='SET NULL (current_version_id)')
    op.create_foreign_key('fk_documents_indexed_version', 'documents', 'document_versions', ['indexed_version_id', 'document_id'], ['document_version_id', 'document_id'], source_schema='rag', referent_schema='rag', ondelete='SET NULL (indexed_version_id)')
    op.create_table('chunks',
    sa.Column('chunk_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('source_type', sa.Enum('document', 'project', 'task', 'comment', 'task_history', name='ck_chunks_source_type', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('document_id', sa.UUID(), nullable=True),
    sa.Column('document_version_id', sa.UUID(), nullable=True),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('task_id', sa.UUID(), nullable=True),
    sa.Column('comment_id', sa.UUID(), nullable=True),
    sa.Column('source_key', sa.UUID(), sa.Computed("CASE source_type WHEN 'document' THEN document_version_id WHEN 'project' THEN project_id WHEN 'task' THEN task_id WHEN 'task_history' THEN task_id WHEN 'comment' THEN comment_id END", persisted=True), nullable=True),
    sa.Column('chunk_index', sa.Integer(), nullable=False),
    sa.Column('content', sa.Text(), nullable=False),
    sa.Column('token_count', sa.Integer(), nullable=False),
    sa.Column('content_hash', sa.CHAR(length=64), nullable=False),
    sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(source_type = 'document' AND document_id IS NOT NULL AND document_version_id IS NOT NULL AND comment_id IS NULL AND (task_id IS NULL OR project_id IS NOT NULL)) OR (source_type = 'project' AND project_id IS NOT NULL AND task_id IS NULL AND comment_id IS NULL AND document_id IS NULL AND document_version_id IS NULL) OR (source_type IN ('task', 'task_history') AND project_id IS NOT NULL AND task_id IS NOT NULL AND comment_id IS NULL AND document_id IS NULL AND document_version_id IS NULL) OR (source_type = 'comment' AND project_id IS NOT NULL AND comment_id IS NOT NULL AND document_id IS NULL AND document_version_id IS NULL)", name='ck_chunks_source_references'),
    sa.CheckConstraint("content_hash ~ '^[0-9a-f]{64}$'", name='ck_chunks_content_hash'),
    sa.CheckConstraint('chunk_index >= 0', name='ck_chunks_index'),
    sa.CheckConstraint('length(content) > 0', name='ck_chunks_content'),
    sa.CheckConstraint('token_count >= 0', name='ck_chunks_token_count'),
    sa.ForeignKeyConstraint(['comment_id', 'organization_id'], ['core.comments.comment_id', 'core.comments.organization_id'], name='fk_chunks_comment_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_id', 'organization_id'], ['rag.documents.document_id', 'rag.documents.organization_id'], name='fk_chunks_document_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_version_id', 'document_id'], ['rag.document_versions.document_version_id', 'rag.document_versions.document_id'], name='fk_chunks_document_version', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_chunks_project_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id', 'project_id'], ['core.tasks.task_id', 'core.tasks.project_id'], name='fk_chunks_task_project', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('chunk_id'),
    sa.UniqueConstraint('chunk_id', 'organization_id', name='uq_chunks_chunk_organization'),
    sa.UniqueConstraint('source_type', 'source_key', 'chunk_index', name='uq_chunks_source_index'),
    schema='rag'
    )
    op.create_index('ix_rag_chunks_comment_id', 'chunks', ['comment_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunks_document_id', 'chunks', ['document_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunks_document_version_id', 'chunks', ['document_version_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_chunks_organization_id'), 'chunks', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunks_organization_project', 'chunks', ['organization_id', 'project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunks_project_id', 'chunks', ['project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunks_task_id', 'chunks', ['task_id'], unique=False, schema='rag')
    op.create_table('ingestion_jobs',
    sa.Column('ingestion_job_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('source_type', sa.Enum('document', 'project', 'task', 'comment', 'task_history', name='ck_ingestion_jobs_source_type', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('kind', sa.Enum('ingest', 'reembed', 'sync', name='ck_ingestion_jobs_kind', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('document_id', sa.UUID(), nullable=True),
    sa.Column('document_version_id', sa.UUID(), nullable=True),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('task_id', sa.UUID(), nullable=True),
    sa.Column('comment_id', sa.UUID(), nullable=True),
    sa.Column('source_key', sa.UUID(), sa.Computed("CASE source_type WHEN 'document' THEN document_version_id WHEN 'project' THEN project_id WHEN 'task' THEN task_id WHEN 'task_history' THEN task_id WHEN 'comment' THEN comment_id END", persisted=True), nullable=True),
    sa.Column('status', sa.Enum('pending', 'processing', 'succeeded', 'failed', 'cancelled', name='ck_ingestion_jobs_status', native_enum=False, create_constraint=True, length=20), server_default='pending', nullable=False),
    sa.Column('stage', sa.Enum('extracting', 'chunking', 'embedding', name='ck_ingestion_jobs_stage', native_enum=False, create_constraint=True, length=20), nullable=True),
    sa.Column('attempts', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('max_attempts', sa.SmallInteger(), server_default=sa.text('3'), nullable=False),
    sa.Column('run_after', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('locked_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('locked_by', sa.String(length=100), nullable=True),
    sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('finished_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(source_type = 'document' AND document_id IS NOT NULL AND document_version_id IS NOT NULL AND comment_id IS NULL AND (task_id IS NULL OR project_id IS NOT NULL)) OR (source_type = 'project' AND project_id IS NOT NULL AND task_id IS NULL AND comment_id IS NULL AND document_id IS NULL AND document_version_id IS NULL) OR (source_type IN ('task', 'task_history') AND project_id IS NOT NULL AND task_id IS NOT NULL AND comment_id IS NULL AND document_id IS NULL AND document_version_id IS NULL) OR (source_type = 'comment' AND project_id IS NOT NULL AND comment_id IS NOT NULL AND document_id IS NULL AND document_version_id IS NULL)", name='ck_ingestion_jobs_source_references'),
    sa.CheckConstraint('attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts', name='ck_ingestion_jobs_attempts'),
    sa.ForeignKeyConstraint(['comment_id', 'organization_id'], ['core.comments.comment_id', 'core.comments.organization_id'], name='fk_ingestion_jobs_comment_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['created_by'], ['core.users.user_id'], name='fk_ingestion_jobs_created_by', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['document_id', 'organization_id'], ['rag.documents.document_id', 'rag.documents.organization_id'], name='fk_ingestion_jobs_document_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['document_version_id', 'document_id'], ['rag.document_versions.document_version_id', 'rag.document_versions.document_id'], name='fk_ingestion_jobs_document_version', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_ingestion_jobs_project_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id', 'project_id'], ['core.tasks.task_id', 'core.tasks.project_id'], name='fk_ingestion_jobs_task_project', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('ingestion_job_id'),
    schema='rag'
    )
    op.create_index('ix_rag_ingestion_jobs_comment_id', 'ingestion_jobs', ['comment_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_ingestion_jobs_created_by'), 'ingestion_jobs', ['created_by'], unique=False, schema='rag')
    op.create_index('ix_rag_ingestion_jobs_document_id', 'ingestion_jobs', ['document_id'], unique=False, schema='rag')
    op.create_index('ix_rag_ingestion_jobs_document_version_id', 'ingestion_jobs', ['document_version_id'], unique=False, schema='rag')
    op.create_index(op.f('ix_rag_ingestion_jobs_organization_id'), 'ingestion_jobs', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_ingestion_jobs_pending_run_after', 'ingestion_jobs', ['run_after'], unique=False, schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.create_index('ix_rag_ingestion_jobs_project_id', 'ingestion_jobs', ['project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_ingestion_jobs_task_id', 'ingestion_jobs', ['task_id'], unique=False, schema='rag')
    op.create_index('uq_ingestion_jobs_active_source', 'ingestion_jobs', ['source_type', 'source_key', 'kind'], unique=True, schema='rag', postgresql_where=sa.text("status IN ('pending', 'processing')"))
    op.create_table('chunk_embeddings',
    sa.Column('embedding_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('chunk_id', sa.UUID(), nullable=False),
    sa.Column('source_type', sa.Enum('document', 'project', 'task', 'comment', 'task_history', name='ck_chunk_embeddings_source_type', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('task_id', sa.UUID(), nullable=True),
    sa.Column('document_id', sa.UUID(), nullable=True),
    sa.Column('comment_id', sa.UUID(), nullable=True),
    sa.Column('embedding_model', sa.String(length=100), nullable=False),
    sa.Column('embedding', pgvector.sqlalchemy.vector.VECTOR(dim=768), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['chunk_id', 'organization_id'], ['rag.chunks.chunk_id', 'rag.chunks.organization_id'], name='fk_chunk_embeddings_chunk_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('embedding_id'),
    sa.UniqueConstraint('chunk_id', 'embedding_model', name='uq_chunk_embeddings_chunk_model'),
    schema='rag'
    )
    op.create_index('ix_rag_chunk_embeddings_embedding_hnsw', 'chunk_embeddings', ['embedding'], unique=False, schema='rag', postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.create_index(op.f('ix_rag_chunk_embeddings_organization_id'), 'chunk_embeddings', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunk_embeddings_organization_project', 'chunk_embeddings', ['organization_id', 'project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_chunk_embeddings_organization_source', 'chunk_embeddings', ['organization_id', 'source_type'], unique=False, schema='rag')

    # One cursor per synchronized source, never synchronized yet
    op.execute(
        "INSERT INTO rag.sync_cursors (source_type) "
        "VALUES ('project'), ('task'), ('comment'), ('task_history')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_rag_chunk_embeddings_organization_source', table_name='chunk_embeddings', schema='rag')
    op.drop_index('ix_rag_chunk_embeddings_organization_project', table_name='chunk_embeddings', schema='rag')
    op.drop_index(op.f('ix_rag_chunk_embeddings_organization_id'), table_name='chunk_embeddings', schema='rag')
    op.drop_index('ix_rag_chunk_embeddings_embedding_hnsw', table_name='chunk_embeddings', schema='rag', postgresql_using='hnsw', postgresql_ops={'embedding': 'vector_cosine_ops'})
    op.drop_table('chunk_embeddings', schema='rag')
    op.drop_index('uq_ingestion_jobs_active_source', table_name='ingestion_jobs', schema='rag', postgresql_where=sa.text("status IN ('pending', 'processing')"))
    op.drop_index('ix_rag_ingestion_jobs_task_id', table_name='ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_ingestion_jobs_project_id', table_name='ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_ingestion_jobs_pending_run_after', table_name='ingestion_jobs', schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.drop_index(op.f('ix_rag_ingestion_jobs_organization_id'), table_name='ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_ingestion_jobs_document_version_id', table_name='ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_ingestion_jobs_document_id', table_name='ingestion_jobs', schema='rag')
    op.drop_index(op.f('ix_rag_ingestion_jobs_created_by'), table_name='ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_ingestion_jobs_comment_id', table_name='ingestion_jobs', schema='rag')
    op.drop_table('ingestion_jobs', schema='rag')
    op.drop_index('ix_rag_chunks_task_id', table_name='chunks', schema='rag')
    op.drop_index('ix_rag_chunks_project_id', table_name='chunks', schema='rag')
    op.drop_index('ix_rag_chunks_organization_project', table_name='chunks', schema='rag')
    op.drop_index(op.f('ix_rag_chunks_organization_id'), table_name='chunks', schema='rag')
    op.drop_index('ix_rag_chunks_document_version_id', table_name='chunks', schema='rag')
    op.drop_index('ix_rag_chunks_document_id', table_name='chunks', schema='rag')
    op.drop_index('ix_rag_chunks_comment_id', table_name='chunks', schema='rag')
    op.drop_table('chunks', schema='rag')
    op.drop_constraint('fk_documents_indexed_version', 'documents', schema='rag', type_='foreignkey')
    op.drop_constraint('fk_documents_current_version', 'documents', schema='rag', type_='foreignkey')
    op.drop_index(op.f('ix_rag_document_versions_organization_id'), table_name='document_versions', schema='rag')
    op.drop_index(op.f('ix_rag_document_versions_created_by'), table_name='document_versions', schema='rag')
    op.drop_table('document_versions', schema='rag')
    op.drop_index(op.f('ix_rag_documents_updated_by'), table_name='documents', schema='rag')
    op.drop_index('ix_rag_documents_task_id', table_name='documents', schema='rag')
    op.drop_index('ix_rag_documents_project_id', table_name='documents', schema='rag')
    op.drop_index('ix_rag_documents_organization_scope', table_name='documents', schema='rag')
    op.drop_index(op.f('ix_rag_documents_organization_id'), table_name='documents', schema='rag')
    op.drop_index('ix_rag_documents_folder_id', table_name='documents', schema='rag')
    op.drop_index(op.f('ix_rag_documents_created_by'), table_name='documents', schema='rag')
    op.drop_table('documents', schema='rag')
    op.drop_index('uq_folders_parent_name', table_name='folders', schema='rag', postgresql_nulls_not_distinct=True)
    op.drop_index(op.f('ix_rag_folders_updated_by'), table_name='folders', schema='rag')
    op.drop_index('ix_rag_folders_project_id', table_name='folders', schema='rag')
    op.drop_index('ix_rag_folders_parent_id', table_name='folders', schema='rag')
    op.drop_index(op.f('ix_rag_folders_organization_id'), table_name='folders', schema='rag')
    op.drop_index(op.f('ix_rag_folders_created_by'), table_name='folders', schema='rag')
    op.drop_table('folders', schema='rag')
    op.drop_table('sync_cursors', schema='rag')
