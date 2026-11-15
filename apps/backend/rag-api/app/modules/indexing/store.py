"""Writes the chunks and embeddings of a source, replacing the ones it had.

Called inside the caller's transaction (does not commit), so readers see either
the old chunks or the new ones, never a mix.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import ColumnElement, delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from .embeddings import ChunkText
from .models import Chunk, ChunkEmbedding, SourceType


@dataclass(frozen=True, slots=True)
class SourceColumns:
    """Columns of the source copied to every chunk and embedding."""

    organization_id: uuid.UUID
    source_type: SourceType
    project_id: uuid.UUID | None
    task_id: uuid.UUID | None = None
    comment_id: uuid.UUID | None = None
    document_id: uuid.UUID | None = None
    document_version_id: uuid.UUID | None = None


async def replace_chunks(
    db: AsyncSession,
    *,
    delete_where: ColumnElement[bool],
    source: SourceColumns,
    chunks: Sequence[ChunkText],
    vectors: Sequence[Sequence[float]],
    embedding_model: str,
) -> None:
    assert len(chunks) == len(vectors)
    # The embeddings of the deleted chunks go with them (CASCADE)
    await db.execute(delete(Chunk).where(delete_where))
    if not chunks:
        return

    chunk_ids = [uuid.uuid7() for _ in chunks]
    await db.execute(
        insert(Chunk),
        [
            {
                "chunk_id": chunk_id,
                "organization_id": source.organization_id,
                "source_type": source.source_type,
                "document_id": source.document_id,
                "document_version_id": source.document_version_id,
                "project_id": source.project_id,
                "task_id": source.task_id,
                "comment_id": source.comment_id,
                "chunk_index": index,
                "content": chunk.content,
                "token_count": chunk.token_count,
                "content_hash": chunk.content_hash,
                "metadata_": chunk.metadata,
            }
            for index, (chunk_id, chunk) in enumerate(zip(chunk_ids, chunks, strict=True))
        ],
    )
    await db.execute(
        insert(ChunkEmbedding),
        [
            {
                "chunk_id": chunk_id,
                "organization_id": source.organization_id,
                "source_type": source.source_type,
                "project_id": source.project_id,
                "task_id": source.task_id,
                "document_id": source.document_id,
                "comment_id": source.comment_id,
                "embedding_model": embedding_model,
                "embedding": list(vector),
            }
            for chunk_id, vector in zip(chunk_ids, vectors, strict=True)
        ],
    )


async def indexed_hashes(
    db: AsyncSession, source_type: SourceType, source_key: uuid.UUID, embedding_model: str
) -> list[str] | None:
    """Hashes of the chunks of a source, in order, if all of them have a vector of
    ``embedding_model`` (None otherwise: it has to be embedded again)."""
    rows = (
        await db.execute(
            select(Chunk.content_hash, func.count(ChunkEmbedding.embedding_id))
            .outerjoin(
                ChunkEmbedding,
                (ChunkEmbedding.chunk_id == Chunk.chunk_id)
                & (ChunkEmbedding.embedding_model == embedding_model),
            )
            .where(Chunk.source_type == source_type, Chunk.source_key == source_key)
            .group_by(Chunk.chunk_id, Chunk.chunk_index, Chunk.content_hash)
            .order_by(Chunk.chunk_index)
        )
    ).all()
    if any(count == 0 for _, count in rows):
        return None
    return [content_hash for content_hash, _ in rows]
