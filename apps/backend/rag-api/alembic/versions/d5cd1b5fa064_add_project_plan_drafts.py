"""add project plan drafts

rag.project_plan_drafts: plannings of new projects proposed from a description
(docs/rag/project-planning-plan.md). Holds the input, the reference projects, the
proposal (epics, tasks, estimates), what was finally applied and the traceability
of the LLM call; it is also the worker's queue (attempts, run_after, lease).

FK (project_id, organization_id) -> core.projects with SET NULL (project_id): the
draft is kept if the created project is deleted. ck_project_plan_drafts_applied:
an applied draft keeps what was applied.

Downgrade drops the table (its data is lost).

Revision ID: d5cd1b5fa064
Revises: 0cf726ca8b17
Create Date: 2026-10-18 03:39:52.971309

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd5cd1b5fa064'
down_revision: Union[str, Sequence[str], None] = '0cf726ca8b17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('project_plan_drafts',
    sa.Column('project_plan_draft_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('requested_by', sa.UUID(), nullable=False),
    sa.Column('project_key', sa.String(length=10), nullable=False),
    sa.Column('project_name', sa.String(length=100), nullable=False),
    sa.Column('description', sa.Text(), nullable=False),
    sa.Column('allowed_project_ids', postgresql.ARRAY(sa.UUID()), nullable=False),
    sa.Column('status', sa.Enum('pending', 'generating', 'ready', 'failed', 'applied', 'discarded', name='ck_project_plan_drafts_status', native_enum=False, create_constraint=True, length=20), server_default='pending', nullable=False),
    sa.Column('stage', sa.Enum('searching', 'reading', 'planning', 'estimating', name='ck_project_plan_drafts_stage', native_enum=False, create_constraint=True, length=20), nullable=True),
    sa.Column('references', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('proposal', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('applied_plan', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('project_id', sa.UUID(), nullable=True),
    sa.Column('llm_model', sa.String(length=100), nullable=True),
    sa.Column('embedding_model', sa.String(length=100), nullable=True),
    sa.Column('prompt_version', sa.String(length=20), nullable=True),
    sa.Column('input_tokens', sa.Integer(), nullable=True),
    sa.Column('output_tokens', sa.Integer(), nullable=True),
    sa.Column('attempts', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('max_attempts', sa.SmallInteger(), server_default=sa.text('3'), nullable=False),
    sa.Column('run_after', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('locked_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('locked_by', sa.String(length=100), nullable=True),
    sa.Column('started_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('finished_at', postgresql.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("status <> 'applied' OR applied_plan IS NOT NULL", name='ck_project_plan_drafts_applied'),
    sa.CheckConstraint('attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts', name='ck_project_plan_drafts_attempts'),
    sa.CheckConstraint('length(description) BETWEEN 1 AND 2000', name='ck_project_plan_drafts_description'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['project_id', 'organization_id'], ['core.projects.project_id', 'core.projects.organization_id'], name='fk_project_plan_drafts_project_organization', ondelete='SET NULL (project_id)'),
    sa.ForeignKeyConstraint(['requested_by'], ['core.users.user_id'], name='fk_project_plan_drafts_requested_by', ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('project_plan_draft_id'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_project_plan_drafts_organization_id'), 'project_plan_drafts', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_project_plan_drafts_pending_run_after', 'project_plan_drafts', ['run_after'], unique=False, schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.create_index('ix_rag_project_plan_drafts_project_id', 'project_plan_drafts', ['project_id'], unique=False, schema='rag')
    op.create_index('ix_rag_project_plan_drafts_requester_created', 'project_plan_drafts', ['organization_id', 'requested_by', 'created_at'], unique=False, schema='rag')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_rag_project_plan_drafts_requester_created', table_name='project_plan_drafts', schema='rag')
    op.drop_index('ix_rag_project_plan_drafts_project_id', table_name='project_plan_drafts', schema='rag')
    op.drop_index('ix_rag_project_plan_drafts_pending_run_after', table_name='project_plan_drafts', schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.drop_index(op.f('ix_rag_project_plan_drafts_organization_id'), table_name='project_plan_drafts', schema='rag')
    op.drop_table('project_plan_drafts', schema='rag')
