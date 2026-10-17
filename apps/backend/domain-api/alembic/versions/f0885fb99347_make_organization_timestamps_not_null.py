"""make organization timestamps not null

core.organizations was the only table with nullable created_at / updated_at
(from its first migration). They become NOT NULL like in the rest of the tables,
and the model gets onupdate=func.now() on updated_at.

Data migration: rows with NULLs are filled in first. created_at takes
updated_at (or now() if both are NULL); updated_at takes created_at.

Downgrade: the columns become nullable again (filled values are kept).

Revision ID: f0885fb99347
Revises: fa471edb70f1
Create Date: 2026-10-17 19:52:38.809380

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'f0885fb99347'
down_revision: Union[str, Sequence[str], None] = 'fa471edb70f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
        UPDATE core.organizations
        SET created_at = COALESCE(created_at, updated_at, CURRENT_TIMESTAMP),
            updated_at = COALESCE(updated_at, created_at, CURRENT_TIMESTAMP)
        WHERE created_at IS NULL OR updated_at IS NULL
    """)
    op.alter_column('organizations', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=False,
               existing_server_default=sa.text('CURRENT_TIMESTAMP'),
               schema='core')
    op.alter_column('organizations', 'updated_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=False,
               existing_server_default=sa.text('CURRENT_TIMESTAMP'),
               schema='core')


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('organizations', 'updated_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=True,
               existing_server_default=sa.text('CURRENT_TIMESTAMP'),
               schema='core')
    op.alter_column('organizations', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=True,
               existing_server_default=sa.text('CURRENT_TIMESTAMP'),
               schema='core')
