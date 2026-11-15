"""document versions start not indexed

Adds the ``not_indexed`` status of rag.document_versions and makes it the default: uploaded
documents are no longer indexed automatically, an admin asks for it (Indexación screen).

Versions that already exist keep their status. ``pending`` versions without an active
ingestion job (e.g. whose job was cancelled) are left as they are.

Downgrade turns ``not_indexed`` versions into ``pending`` before restoring the old CHECK
(a pending version with no job is simply never processed until it is queued again).

Revision ID: b2d94e7a1c35
Revises: 9e3a6c1f2b74
Create Date: 2026-11-11 10:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b2d94e7a1c35"
down_revision: Union[str, Sequence[str], None] = "9e3a6c1f2b74"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD = "'pending', 'processing', 'indexed', 'failed'"
NEW = "'not_indexed', 'pending', 'processing', 'indexed', 'failed'"


def _replace_check(values: str) -> None:
    op.drop_constraint("ck_document_versions_status", "document_versions", schema="rag")
    op.create_check_constraint(
        "ck_document_versions_status",
        "document_versions",
        f"status IN ({values})",
        schema="rag",
    )


def upgrade() -> None:
    """Upgrade schema."""
    _replace_check(NEW)
    op.alter_column(
        "document_versions", "status", server_default="not_indexed", schema="rag"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("UPDATE rag.document_versions SET status = 'pending' WHERE status = 'not_indexed'")
    op.alter_column("document_versions", "status", server_default="pending", schema="rag")
    _replace_check(OLD)
