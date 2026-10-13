"""add superadmin flag and reduce roles to admin and member

New role model:
- superadmin: platform-wide flag on core.users (is_superadmin). Full control
  over every organization without needing a membership.
- admin: full control over the organizations where the user is a member.
- member: limited access inside its organizations.

Data migration: 'owner' memberships become 'admin' and 'guest' memberships
become 'member'. Then ck_memberships_role only accepts ('admin', 'member').

Downgrade is lossy: the CHECK accepts the four old roles again, but who was
'owner' or 'guest' cannot be recovered (they stay 'admin' / 'member'), and
is_superadmin is dropped.

Revision ID: d47e1efb466c
Revises: a7a5064ee3bf
Create Date: 2026-10-13 18:13:34.627803

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd47e1efb466c'
down_revision: Union[str, Sequence[str], None] = 'a7a5064ee3bf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Platform role
    op.add_column(
        'users',
        sa.Column('is_superadmin', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        schema='core',
    )

    # 2. Organization roles: owner -> admin, guest -> member
    op.drop_constraint('ck_memberships_role', 'memberships', schema='core', type_='check')
    op.execute("UPDATE core.memberships SET role = 'admin' WHERE role = 'owner'")
    op.execute("UPDATE core.memberships SET role = 'member' WHERE role = 'guest'")
    op.create_check_constraint(
        'ck_memberships_role', 'memberships', "role IN ('admin', 'member')", schema='core'
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_memberships_role', 'memberships', schema='core', type_='check')
    op.create_check_constraint(
        'ck_memberships_role',
        'memberships',
        "role IN ('owner', 'admin', 'member', 'guest')",
        schema='core',
    )
    op.drop_column('users', 'is_superadmin', schema='core')
