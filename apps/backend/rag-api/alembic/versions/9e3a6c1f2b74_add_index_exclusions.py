"""add index exclusions

rag.index_exclusions: projects, tasks, comments and documents that an organization admin
keeps out of the index. Excluded sources are not indexed and their chunks are removed
(app/modules/indexing/exclusions.py).

source_id has no FK because it points to a different table depending on scope.

Downgrade drops the table (the exclusions are lost; everything is indexed again on the
next polling pass).

Revision ID: 9e3a6c1f2b74
Revises: 8c41d7a9b5e2
Create Date: 2026-11-10 23:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9e3a6c1f2b74"
down_revision: Union[str, Sequence[str], None] = "8c41d7a9b5e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "index_exclusions",
        sa.Column(
            "exclusion_id", sa.UUID(), server_default=sa.text("uuidv7()"), nullable=False
        ),
        sa.Column(
            "scope",
            sa.Enum(
                "project",
                "task",
                "comment",
                "document",
                name="ck_index_exclusions_scope",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("source_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["core.users.user_id"],
            name="fk_index_exclusions_created_by",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["core.organizations.organization_id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("exclusion_id"),
        sa.UniqueConstraint("scope", "source_id", name="uq_index_exclusions_scope_source"),
        schema="rag",
    )
    op.create_index(
        op.f("ix_rag_index_exclusions_created_by"),
        "index_exclusions",
        ["created_by"],
        unique=False,
        schema="rag",
    )
    op.create_index(
        op.f("ix_rag_index_exclusions_organization_id"),
        "index_exclusions",
        ["organization_id"],
        unique=False,
        schema="rag",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        op.f("ix_rag_index_exclusions_organization_id"),
        table_name="index_exclusions",
        schema="rag",
    )
    op.drop_index(
        op.f("ix_rag_index_exclusions_created_by"), table_name="index_exclusions", schema="rag"
    )
    op.drop_table("index_exclusions", schema="rag")
