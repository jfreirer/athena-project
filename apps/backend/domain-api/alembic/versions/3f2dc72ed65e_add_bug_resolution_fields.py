"""add bug resolution fields

How a bug was resolved, so it can be used as a reference for new bugs (resolution
proposals of rag-api, docs/rag/bug-resolution-plan.md). All optional: existing bugs
are left undocumented and closing a bug does not require them.

- resolution: VARCHAR(20) + ck_bug_details_resolution (fixed, duplicate,
  cannot_reproduce, wont_fix, works_as_designed).
- root_cause, resolution_summary: Text (length checked by the API).
- fixed_in_version: VARCHAR(50), counterpart of affected_version.

Their changes go to the history as bug_changed events (long texts without values).

No data migration. Downgrade drops the columns (their data is lost).

Revision ID: 3f2dc72ed65e
Revises: f4dfa08be1ff
Create Date: 2026-10-18 03:10:43.483724

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3f2dc72ed65e'
down_revision: Union[str, Sequence[str], None] = 'f4dfa08be1ff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('bug_details', sa.Column('resolution', sa.String(length=20), nullable=True), schema='core')
    op.create_check_constraint(
        'ck_bug_details_resolution',
        'bug_details',
        "resolution IN ('fixed', 'duplicate', 'cannot_reproduce', 'wont_fix', 'works_as_designed')",
        schema='core',
    )
    op.add_column('bug_details', sa.Column('root_cause', sa.Text(), nullable=True), schema='core')
    op.add_column('bug_details', sa.Column('resolution_summary', sa.Text(), nullable=True), schema='core')
    op.add_column('bug_details', sa.Column('fixed_in_version', sa.String(length=50), nullable=True), schema='core')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('bug_details', 'fixed_in_version', schema='core')
    op.drop_column('bug_details', 'resolution_summary', schema='core')
    op.drop_column('bug_details', 'root_cause', schema='core')
    op.drop_constraint('ck_bug_details_resolution', 'bug_details', schema='core', type_='check')
    op.drop_column('bug_details', 'resolution', schema='core')
