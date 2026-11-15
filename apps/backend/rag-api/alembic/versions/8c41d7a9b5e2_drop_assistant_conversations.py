"""drop assistant conversations

The assistant no longer stores conversations: the client keeps the thread and sends the
previous turns with each question (POST /assistant/query), so these tables are unused.

Upgrade drops rag.assistant_messages and rag.assistant_conversations (their data is lost).
Downgrade recreates them, empty.

Revision ID: 8c41d7a9b5e2
Revises: 3b7f5f2c9e11
Create Date: 2026-11-10 22:30:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8c41d7a9b5e2"
down_revision: Union[str, Sequence[str], None] = "3b7f5f2c9e11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(
        "ix_rag_assistant_messages_conversation_created",
        table_name="assistant_messages",
        schema="rag",
    )
    op.drop_index(
        op.f("ix_rag_assistant_messages_organization_id"),
        table_name="assistant_messages",
        schema="rag",
    )
    op.drop_table("assistant_messages", schema="rag")
    op.drop_index(
        "ix_rag_assistant_conversations_project_id",
        table_name="assistant_conversations",
        schema="rag",
    )
    op.drop_index(
        "ix_rag_assistant_conversations_owner_updated",
        table_name="assistant_conversations",
        schema="rag",
    )
    op.drop_index(
        op.f("ix_rag_assistant_conversations_organization_id"),
        table_name="assistant_conversations",
        schema="rag",
    )
    op.drop_table("assistant_conversations", schema="rag")


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table(
        "assistant_conversations",
        sa.Column(
            "assistant_conversation_id",
            sa.UUID(),
            server_default=sa.text("uuidv7()"),
            nullable=False,
        ),
        sa.Column("requested_by", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.CheckConstraint(
            "title IS NULL OR length(title) BETWEEN 1 AND 255",
            name="ck_assistant_conversations_title",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["core.organizations.organization_id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_assistant_conversations_project_organization",
            ondelete="SET NULL (project_id)",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by"],
            ["core.users.user_id"],
            name="fk_assistant_conversations_requested_by",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("assistant_conversation_id"),
        sa.UniqueConstraint(
            "assistant_conversation_id",
            "organization_id",
            name="uq_assistant_conversations_conversation_organization",
        ),
        schema="rag",
    )
    op.create_index(
        op.f("ix_rag_assistant_conversations_organization_id"),
        "assistant_conversations",
        ["organization_id"],
        unique=False,
        schema="rag",
    )
    op.create_index(
        "ix_rag_assistant_conversations_owner_updated",
        "assistant_conversations",
        ["organization_id", "requested_by", "updated_at"],
        unique=False,
        schema="rag",
    )
    op.create_index(
        "ix_rag_assistant_conversations_project_id",
        "assistant_conversations",
        ["project_id"],
        unique=False,
        schema="rag",
    )

    op.create_table(
        "assistant_messages",
        sa.Column(
            "assistant_message_id",
            sa.UUID(),
            server_default=sa.text("uuidv7()"),
            nullable=False,
        ),
        sa.Column("assistant_conversation_id", sa.UUID(), nullable=False),
        sa.Column(
            "role",
            sa.Enum(
                "user",
                "assistant",
                name="ck_assistant_messages_role",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "sources",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.CheckConstraint(
            "length(content) BETWEEN 1 AND 4000",
            name="ck_assistant_messages_content",
        ),
        sa.ForeignKeyConstraint(
            ["assistant_conversation_id", "organization_id"],
            [
                "rag.assistant_conversations.assistant_conversation_id",
                "rag.assistant_conversations.organization_id",
            ],
            name="fk_assistant_messages_conversation_organization",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["core.organizations.organization_id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("assistant_message_id"),
        schema="rag",
    )
    op.create_index(
        op.f("ix_rag_assistant_messages_organization_id"),
        "assistant_messages",
        ["organization_id"],
        unique=False,
        schema="rag",
    )
    op.create_index(
        "ix_rag_assistant_messages_conversation_created",
        "assistant_messages",
        ["assistant_conversation_id", "created_at"],
        unique=False,
        schema="rag",
    )
