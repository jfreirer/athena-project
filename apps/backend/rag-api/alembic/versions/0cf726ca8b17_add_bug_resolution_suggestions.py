"""add bug resolution suggestions

Resolution proposals of unresolved bugs (docs/rag/bug-resolution-plan.md).

- rag.bug_resolution_suggestions: one request of proposals for a bug, with the
  snapshot of the bug, the similar resolved bugs found, the proposals and the
  traceability of the LLM call. It is also the worker's queue (attempts,
  run_after, lease). FK (task_id, project_id) -> core.tasks CASCADE: deleting the
  bug deletes its suggestions.
- rag.bug_resolution_feedback: one rating per user and suggestion (useful /
  not_useful), CASCADE with the suggestion.

Requires core migrated by domain-api up to 3f2dc72ed65e (bug resolution fields are
read through domain-api, not by FK, but the plan ships them together).

Downgrade drops both tables (their data is lost).

Revision ID: 0cf726ca8b17
Revises: a134f587e17a
Create Date: 2026-10-18 03:13:50.835821

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0cf726ca8b17'
down_revision: Union[str, Sequence[str], None] = 'a134f587e17a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('bug_resolution_suggestions',
    sa.Column('bug_resolution_suggestion_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('project_id', sa.UUID(), nullable=False),
    sa.Column('task_id', sa.UUID(), nullable=False),
    sa.Column('requested_by', sa.UUID(), nullable=False),
    sa.Column('input_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('input_hash', sa.CHAR(length=64), nullable=False),
    sa.Column('allowed_project_ids', postgresql.ARRAY(sa.UUID()), nullable=False),
    sa.Column('status', sa.Enum('pending', 'generating', 'ready', 'no_references', 'failed', name='ck_bug_resolution_suggestions_status', native_enum=False, create_constraint=True, length=20), server_default='pending', nullable=False),
    sa.Column('stage', sa.Enum('searching', 'reading', 'drafting', name='ck_bug_resolution_suggestions_stage', native_enum=False, create_constraint=True, length=20), nullable=True),
    sa.Column('similar_bugs', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
    sa.Column('proposals', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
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
    sa.CheckConstraint("input_hash ~ '^[0-9a-f]{64}$'", name='ck_bug_resolution_suggestions_input_hash'),
    sa.CheckConstraint('attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts', name='ck_bug_resolution_suggestions_attempts'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['requested_by'], ['core.users.user_id'], name='fk_bug_resolution_suggestions_requested_by', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['task_id', 'project_id'], ['core.tasks.task_id', 'core.tasks.project_id'], name='fk_bug_resolution_suggestions_task_project', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('bug_resolution_suggestion_id'),
    sa.UniqueConstraint('bug_resolution_suggestion_id', 'organization_id', name='uq_bug_resolution_suggestions_suggestion_organization'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_bug_resolution_suggestions_organization_id'), 'bug_resolution_suggestions', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_bug_resolution_suggestions_pending_run_after', 'bug_resolution_suggestions', ['run_after'], unique=False, schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.create_index('ix_rag_bug_resolution_suggestions_requester_created', 'bug_resolution_suggestions', ['organization_id', 'requested_by', 'created_at'], unique=False, schema='rag')
    op.create_index('ix_rag_bug_resolution_suggestions_task_created', 'bug_resolution_suggestions', ['task_id', 'created_at'], unique=False, schema='rag')
    op.create_index('ix_rag_bug_resolution_suggestions_task_input', 'bug_resolution_suggestions', ['task_id', 'input_hash'], unique=False, schema='rag')
    op.create_table('bug_resolution_feedback',
    sa.Column('bug_resolution_feedback_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('bug_resolution_suggestion_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('rating', sa.Enum('useful', 'not_useful', name='ck_bug_resolution_feedback_rating', native_enum=False, create_constraint=True, length=20), nullable=False),
    sa.Column('proposal_index', sa.SmallInteger(), nullable=True),
    sa.Column('comment', sa.String(length=1000), nullable=True),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('proposal_index IS NULL OR proposal_index >= 0', name='ck_bug_resolution_feedback_proposal_index'),
    sa.ForeignKeyConstraint(['bug_resolution_suggestion_id', 'organization_id'], ['rag.bug_resolution_suggestions.bug_resolution_suggestion_id', 'rag.bug_resolution_suggestions.organization_id'], name='fk_bug_resolution_feedback_suggestion_organization', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['core.users.user_id'], name='fk_bug_resolution_feedback_user', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('bug_resolution_feedback_id'),
    sa.UniqueConstraint('bug_resolution_suggestion_id', 'user_id', name='uq_bug_resolution_feedback_suggestion_user'),
    schema='rag'
    )
    op.create_index(op.f('ix_rag_bug_resolution_feedback_organization_id'), 'bug_resolution_feedback', ['organization_id'], unique=False, schema='rag')
    op.create_index('ix_rag_bug_resolution_feedback_user_id', 'bug_resolution_feedback', ['user_id'], unique=False, schema='rag')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_rag_bug_resolution_feedback_user_id', table_name='bug_resolution_feedback', schema='rag')
    op.drop_index(op.f('ix_rag_bug_resolution_feedback_organization_id'), table_name='bug_resolution_feedback', schema='rag')
    op.drop_table('bug_resolution_feedback', schema='rag')
    op.drop_index('ix_rag_bug_resolution_suggestions_task_input', table_name='bug_resolution_suggestions', schema='rag')
    op.drop_index('ix_rag_bug_resolution_suggestions_task_created', table_name='bug_resolution_suggestions', schema='rag')
    op.drop_index('ix_rag_bug_resolution_suggestions_requester_created', table_name='bug_resolution_suggestions', schema='rag')
    op.drop_index('ix_rag_bug_resolution_suggestions_pending_run_after', table_name='bug_resolution_suggestions', schema='rag', postgresql_where=sa.text("status = 'pending'"))
    op.drop_index(op.f('ix_rag_bug_resolution_suggestions_organization_id'), table_name='bug_resolution_suggestions', schema='rag')
    op.drop_table('bug_resolution_suggestions', schema='rag')
