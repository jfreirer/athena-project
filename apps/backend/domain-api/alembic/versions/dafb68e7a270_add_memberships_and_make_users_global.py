"""add memberships and make users global

Users stop belonging to a single organization (users.organization_id is removed)
and become global persons. The user <-> organization relation, with its role,
lives in core.memberships.

Data migration: every existing user gets a membership in its current
organization with role 'member'; then the oldest active user of each
organization is promoted to 'owner'.

Downgrade: users.organization_id is restored from the user's highest-role
membership. It fails if a user has no membership at all (NOT NULL), and
memberships beyond the first one per user are lost.

Revision ID: dafb68e7a270
Revises: 087ee885fd08
Create Date: 2026-10-06 10:31:08.063573

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'dafb68e7a270'
down_revision: Union[str, Sequence[str], None] = '087ee885fd08'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. New table
    op.create_table('memberships',
    sa.Column('membership_id', sa.UUID(), server_default=sa.text('uuidv7()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('organization_id', sa.UUID(), nullable=False),
    sa.Column('role', sa.String(length=20), nullable=False),
    sa.Column('created_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.Column('updated_at', postgresql.TIMESTAMP(timezone=True), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
    sa.CheckConstraint("role IN ('owner', 'admin', 'member', 'guest')", name='ck_memberships_role'),
    sa.ForeignKeyConstraint(['organization_id'], ['core.organizations.organization_id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['core.users.user_id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('membership_id'),
    sa.UniqueConstraint('user_id', 'organization_id', name='uq_memberships_user_organization'),
    schema='core'
    )
    op.create_index(op.f('ix_core_memberships_organization_id'), 'memberships', ['organization_id'], unique=False, schema='core')

    # 2. Data migration: users.organization_id -> memberships
    op.execute("""
        INSERT INTO core.memberships (user_id, organization_id, role, created_at, updated_at)
        SELECT user_id, organization_id, 'member', created_at, created_at
        FROM core.users
    """)
    op.execute("""
        UPDATE core.memberships m
        SET role = 'owner'
        FROM (
            SELECT DISTINCT ON (organization_id) user_id, organization_id
            FROM core.users
            WHERE NOT disabled
            ORDER BY organization_id, created_at, user_id
        ) first_user
        WHERE m.user_id = first_user.user_id
          AND m.organization_id = first_user.organization_id
    """)

    # 3. Users become global
    op.drop_index(op.f('ix_core_users_organization_id'), table_name='users', schema='core')
    op.drop_constraint(op.f('users_organization_id_fkey'), 'users', schema='core', type_='foreignkey')
    op.drop_column('users', 'organization_id', schema='core')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('users', sa.Column('organization_id', sa.UUID(), autoincrement=False, nullable=True), schema='core')
    op.execute("""
        UPDATE core.users u
        SET organization_id = m.organization_id
        FROM (
            SELECT DISTINCT ON (user_id) user_id, organization_id
            FROM core.memberships
            ORDER BY user_id,
                     CASE role WHEN 'owner' THEN 0 WHEN 'admin' THEN 1 WHEN 'member' THEN 2 ELSE 3 END,
                     created_at
        ) m
        WHERE u.user_id = m.user_id
    """)
    # Fails if some user has no membership
    op.alter_column('users', 'organization_id', nullable=False, schema='core')
    op.create_foreign_key(op.f('users_organization_id_fkey'), 'users', 'organizations', ['organization_id'], ['organization_id'], source_schema='core', referent_schema='core', ondelete='RESTRICT')
    op.create_index(op.f('ix_core_users_organization_id'), 'users', ['organization_id'], unique=False, schema='core')
    op.drop_index(op.f('ix_core_memberships_organization_id'), table_name='memberships', schema='core')
    op.drop_table('memberships', schema='core')
