"""add app settings

rag.app_settings: one row with the application-wide settings of the platform superadmin: the
Google API key (encrypted) and whether content is indexed automatically. It is created empty;
no row means the defaults (key from the environment, automatic indexing off).

Downgrade drops the table (the settings are lost).

Revision ID: c7f1a8d3e925
Revises: b2d94e7a1c35
Create Date: 2026-11-11 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7f1a8d3e925"
down_revision: Union[str, Sequence[str], None] = "b2d94e7a1c35"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "app_settings",
        sa.Column("singleton", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("google_api_key_encrypted", sa.Text(), nullable=True),
        sa.Column("auto_indexing", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("updated_by", sa.UUID(), nullable=True),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("singleton", name="ck_app_settings_singleton"),
        sa.ForeignKeyConstraint(
            ["updated_by"],
            ["core.users.user_id"],
            name="fk_app_settings_updated_by",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("singleton"),
        schema="rag",
    )
    op.create_index(
        op.f("ix_rag_app_settings_updated_by"),
        "app_settings",
        ["updated_by"],
        unique=False,
        schema="rag",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        op.f("ix_rag_app_settings_updated_by"), table_name="app_settings", schema="rag"
    )
    op.drop_table("app_settings", schema="rag")
