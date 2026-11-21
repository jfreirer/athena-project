"""add chunks full-text search

rag.chunks.content_tsv: lexemes of the text of each chunk (generated, Spanish) with a GIN
index. Search merges it with the vectors: a code like ATH-12 or an error name is found
by its letters, which an embedding does not guarantee.

Existing rows get their lexemes when the column is added (the table is rewritten once).
Downgrade drops the column and its index.

Revision ID: e4b8c2f1a7d3
Revises: c7f1a8d3e925
Create Date: 2026-11-21 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e4b8c2f1a7d3"
down_revision: Union[str, Sequence[str], None] = "c7f1a8d3e925"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "ALTER TABLE rag.chunks ADD COLUMN content_tsv tsvector "
        "GENERATED ALWAYS AS (to_tsvector('spanish', content)) STORED"
    )
    op.create_index(
        "ix_rag_chunks_content_tsv",
        "chunks",
        ["content_tsv"],
        schema="rag",
        postgresql_using="gin",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_rag_chunks_content_tsv", table_name="chunks", schema="rag")
    op.drop_column("chunks", "content_tsv", schema="rag")
