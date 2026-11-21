"""Search over the unified index, always filtered by organization and by the projects
the user can see.

Vector search (rag.chunk_embeddings) finds what a text means. The HNSW index is
approximate: with filters, a plain index scan may return fewer rows than asked. pgvector
>= 0.8 iterative scans keep reading the index until the filtered results are enough
(``hnsw.iterative_scan``); results are re-ordered by distance afterwards
(``relaxed_order``).

Full-text search (rag.chunks.content_tsv) finds what a text says: codes like ATH-12,
error names, versions, which an embedding does not guarantee to find. ``hybrid_search``
merges both lists by reciprocal rank fusion. A chunk that has a code of the query is an
exact match and is kept whatever its similarity.
"""

import dataclasses
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.indexing.models import SourceType

# Candidates explored by the HNSW index (higher: better recall, slower)
EF_SEARCH = 100


@dataclass(frozen=True, slots=True)
class SearchFilters:
    """Who may see what (mandatory) and what to look for (optional)."""

    organization_id: uuid.UUID
    # Projects visible for the user: content of other projects is never returned.
    # Organization content (project_id null) is always visible
    visible_project_ids: Sequence[uuid.UUID]
    source_types: Sequence[SourceType] | None = None
    project_ids: Sequence[uuid.UUID] | None = None
    task_id: uuid.UUID | None = None
    document_id: uuid.UUID | None = None
    # Only chunks of work items of these types (tasks: task, bug...)
    task_types: Sequence[str] | None = None
    exclude_task_ids: Sequence[uuid.UUID] = field(default_factory=tuple)
    # Exclude organization content (project_id null)
    only_projects: bool = False


@dataclass(frozen=True, slots=True)
class Hit:
    chunk_id: uuid.UUID
    source_type: SourceType
    similarity: float
    content: str
    metadata: dict[str, Any]
    project_id: uuid.UUID | None
    task_id: uuid.UUID | None
    comment_id: uuid.UUID | None
    document_id: uuid.UUID | None
    chunk_index: int
    # It has a code of the query (ATH-12, ERR_4012...): it answers the question whatever
    # its similarity. Only set by ``hybrid_search``
    exact: bool = False


def _conditions(
    filters: SearchFilters, embedding_model: str, limit: int
) -> tuple[list[str], dict[str, Any]]:
    """The WHERE of a search (chunks ``c`` joined with their embeddings ``e``)."""
    conditions = [
        "e.organization_id = :organization_id",
        "e.embedding_model = :embedding_model",
        "(e.project_id = ANY(:visible_project_ids)"
        + ("" if filters.only_projects else " OR e.project_id IS NULL")
        + ")",
    ]
    params: dict[str, Any] = {
        "organization_id": filters.organization_id,
        "embedding_model": embedding_model,
        "visible_project_ids": list(filters.visible_project_ids),
        "limit": limit,
    }
    if filters.source_types:
        conditions.append("e.source_type = ANY(:source_types)")
        params["source_types"] = [str(source_type) for source_type in filters.source_types]
    if filters.project_ids is not None:
        conditions.append("e.project_id = ANY(:project_ids)")
        params["project_ids"] = list(filters.project_ids)
    if filters.task_id is not None:
        conditions.append("e.task_id = :task_id")
        params["task_id"] = filters.task_id
    if filters.document_id is not None:
        conditions.append("e.document_id = :document_id")
        params["document_id"] = filters.document_id
    if filters.exclude_task_ids:
        conditions.append("(e.task_id IS NULL OR e.task_id <> ALL(:exclude_task_ids))")
        params["exclude_task_ids"] = list(filters.exclude_task_ids)
    if filters.task_types:
        conditions.append("c.metadata ->> 'task_type' = ANY(:task_types)")
        params["task_types"] = list(filters.task_types)
    return conditions, params


async def vector_search(
    db: AsyncSession,
    vector: Sequence[float],
    filters: SearchFilters,
    *,
    embedding_model: str,
    limit: int,
) -> list[Hit]:
    conditions, params = _conditions(filters, embedding_model, limit)
    params["vector"] = str(list(vector))

    await db.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))
    await db.execute(text(f"SET LOCAL hnsw.ef_search = {EF_SEARCH}"))
    rows = (
        await db.execute(
            text(
                "WITH nearest AS MATERIALIZED ("
                " SELECT c.chunk_id, c.source_type, c.content, c.metadata, c.project_id,"
                " c.task_id, c.comment_id, c.document_id, c.chunk_index,"
                " e.embedding <=> CAST(:vector AS vector) AS distance"
                " FROM rag.chunk_embeddings e JOIN rag.chunks c ON c.chunk_id = e.chunk_id"
                f" WHERE {' AND '.join(conditions)}"
                " ORDER BY e.embedding <=> CAST(:vector AS vector) LIMIT :limit"
                ") SELECT * FROM nearest ORDER BY distance"
            ),
            params,
        )
    ).all()
    return [_hit(row) for row in rows]


def _hit(row) -> Hit:
    return Hit(
        chunk_id=row.chunk_id,
        source_type=SourceType(row.source_type),
        similarity=1 - row.distance,
        content=row.content,
        metadata=row.metadata,
        project_id=row.project_id,
        task_id=row.task_id,
        comment_id=row.comment_id,
        document_id=row.document_id,
        chunk_index=row.chunk_index,
    )


# FULL TEXT

# What looks like a code: starts with a letter and has a digit (ATH-12, ERR_4012, v2.3.1)
CODE = re.compile(r"(?<![\w.-])(?=[\w.-]*\d)[A-Za-z][\w.-]{1,40}(?![\w])")
MAX_CODES = 5


def query_codes(query: str) -> list[str]:
    """The codes in a query, without repeats (ATH-12, ERR_4012, v2.3.1...)."""
    found = (match.group(0).rstrip(".-") for match in CODE.finditer(query))
    return list(dict.fromkeys(code for code in found if len(code) > 2))[:MAX_CODES]


def has_code(content: str, codes: Sequence[str]) -> bool:
    """Whether the text has one of the codes as a whole (ATH-12 is not in ATH-123)."""
    return any(
        re.search(rf"(?<![\w.-]){re.escape(code)}(?![\w])", content, re.IGNORECASE)
        for code in codes
    )


async def lexical_search(
    db: AsyncSession,
    vector: Sequence[float],
    query: str,
    filters: SearchFilters,
    *,
    embedding_model: str,
    limit: int,
) -> list[Hit]:
    """Chunks that say what the query says, best first: all its words, or any of its
    codes. Their similarity is the real one (the vector is only used to measure it)."""
    conditions, params = _conditions(filters, embedding_model, limit)
    codes = query_codes(query)
    params["vector"] = str(list(vector))
    params["query"] = query
    expression = "websearch_to_tsquery('spanish', :query)"
    for index, code in enumerate(codes):
        params[f"code{index}"] = code
        expression += f" || websearch_to_tsquery('spanish', :code{index})"
    rows = (
        await db.execute(
            text(
                f"WITH q AS (SELECT ({expression}) AS tsq)"
                " SELECT c.chunk_id, c.source_type, c.content, c.metadata, c.project_id,"
                " c.task_id, c.comment_id, c.document_id, c.chunk_index,"
                " e.embedding <=> CAST(:vector AS vector) AS distance"
                " FROM q, rag.chunks c JOIN rag.chunk_embeddings e ON e.chunk_id = c.chunk_id"
                f" WHERE c.content_tsv @@ q.tsq AND {' AND '.join(conditions)}"
                " ORDER BY ts_rank_cd(c.content_tsv, q.tsq) DESC, c.chunk_id LIMIT :limit"
            ),
            params,
        )
    ).all()
    return [dataclasses.replace(_hit(row), exact=has_code(row.content, codes)) for row in rows]


async def hybrid_search(
    db: AsyncSession,
    vector: Sequence[float],
    query: str,
    filters: SearchFilters,
    *,
    embedding_model: str,
    limit: int,
) -> list[Hit]:
    """The best ``limit`` chunks by meaning and by words: both lists merged by reciprocal
    rank fusion. Without full-text matches it is the vector order. ``similarity`` is
    always the cosine one; check ``exact`` before dropping a hit for a low similarity."""
    semantic = await vector_search(
        db, vector, filters, embedding_model=embedding_model, limit=limit
    )
    lexical = await lexical_search(
        db, vector, query, filters, embedding_model=embedding_model, limit=limit
    )
    if not lexical:
        return semantic
    k = settings.rrf_k
    scores: dict[uuid.UUID, float] = {}
    hits: dict[uuid.UUID, Hit] = {}
    for hits_list in (semantic, lexical):
        for rank, hit in enumerate(hits_list, start=1):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1 / (k + rank)
            if hit.chunk_id not in hits or hit.exact:
                hits[hit.chunk_id] = hit
    # The chunk with the code goes first: it is what was asked for
    for chunk_id, hit in hits.items():
        if hit.exact:
            scores[chunk_id] += 1 / k
    ranked = sorted(hits.values(), key=lambda hit: scores[hit.chunk_id], reverse=True)
    return ranked[:limit]


@dataclass(frozen=True, slots=True)
class SimilarTask:
    task_id: uuid.UUID
    project_id: uuid.UUID
    similarity: float


async def similar_tasks(
    db: AsyncSession,
    vectors: Sequence[Sequence[float]],
    filters: SearchFilters,
    *,
    embedding_model: str,
    limit: int,
) -> list[list[SimilarTask]]:
    """For each draft vector, the most similar work items (one entry per task, with
    the similarity of its best chunk), most similar first."""
    filters = SearchFilters(
        organization_id=filters.organization_id,
        visible_project_ids=filters.visible_project_ids,
        source_types=[SourceType.TASK],
        project_ids=filters.project_ids,
        task_types=filters.task_types,
        exclude_task_ids=filters.exclude_task_ids,
        only_projects=True,
    )
    results = []
    for vector in vectors:
        # Long tasks have several chunks: ask for more to get ``limit`` distinct tasks
        hits = await vector_search(
            db, vector, filters, embedding_model=embedding_model, limit=limit * 3
        )
        best: dict[uuid.UUID, SimilarTask] = {}
        for hit in hits:
            assert hit.task_id is not None and hit.project_id is not None
            if hit.task_id not in best or hit.similarity > best[hit.task_id].similarity:
                best[hit.task_id] = SimilarTask(hit.task_id, hit.project_id, hit.similarity)
        ranked = sorted(best.values(), key=lambda task: task.similarity, reverse=True)
        results.append(ranked[:limit])
    return results
