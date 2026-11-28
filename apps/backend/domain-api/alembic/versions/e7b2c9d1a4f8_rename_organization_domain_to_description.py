"""rename organization domain to description

Revision ID: e7b2c9d1a4f8
Revises: c1a9b7e2d4f6
Create Date: 2026-11-28 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'e7b2c9d1a4f8'
down_revision: Union[str, Sequence[str], None] = 'c1a9b7e2d4f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # The values are kept: they become free text, so they are no longer unique
    op.drop_constraint('organizations_domain_key', 'organizations', schema='core', type_='unique')
    op.alter_column('organizations', 'domain', new_column_name='description', schema='core')


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('organizations', 'description', new_column_name='domain', schema='core')
    op.create_unique_constraint('organizations_domain_key', 'organizations', ['domain'], schema='core')
