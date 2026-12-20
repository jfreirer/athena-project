"""add the contributor organization role

The organization roles become ``contributor`` < ``member`` < ``admin``:

- contributor: shown as "Miembro". Sees the user's own workspace (home and projects),
  creates tasks in the projects it belongs to and nothing else: no projects, no people
  or workflows of a project, nothing of the organization (members, teams, documents).
- member: shown as "Project Manager" (unchanged: the stored value is the same).
- admin: unchanged.

Only the CHECK constraint changes; no row is touched, so nobody changes role.

Downgrade: contributors become members (the lowest role the old model has), and the
CHECK goes back to the two old values.

Revision ID: c1a9b7e2d4f6
Revises: 3f2dc72ed65e
Create Date: 2026-11-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c1a9b7e2d4f6'
down_revision: Union[str, Sequence[str], None] = '3f2dc72ed65e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint('ck_memberships_role', 'memberships', schema='core', type_='check')
    op.create_check_constraint(
        'ck_memberships_role',
        'memberships',
        "role IN ('admin', 'member', 'contributor')",
        schema='core',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('ck_memberships_role', 'memberships', schema='core', type_='check')
    op.execute("UPDATE core.memberships SET role = 'member' WHERE role = 'contributor'")
    op.create_check_constraint(
        'ck_memberships_role', 'memberships', "role IN ('admin', 'member')", schema='core'
    )
