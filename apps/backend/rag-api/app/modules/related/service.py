"""Related content of a saved work item: similar tasks and documents, from the vector
already stored for it (no embedding call). Comments are not included."""

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.external_tables import projects, tasks
from app.modules.documents.models import Document
from app.modules.estimates.effort import EffortSource
from app.modules.indexing.models import Chunk, ChunkEmbedding, SourceType
from app.modules.search.service import SearchFilters, similar_tasks, vector_search

from .schemas import RelatedDocument, RelatedItems, RelatedTask


async def task_vector(db: AsyncSession, task_id: uuid.UUID) -> list[float] | None:
    """The stored vector of the task's own text (None: not indexed yet)."""
    vector = (
        await db.execute(
            select(ChunkEmbedding.embedding)
            .join(Chunk, Chunk.chunk_id == ChunkEmbedding.chunk_id)
            .where(
                Chunk.task_id == task_id,
                Chunk.source_type == SourceType.TASK,
                ChunkEmbedding.embedding_model == settings.embedding_model_id,
            )
            .order_by(Chunk.chunk_index)
            .limit(1)
        )
    ).scalar_one_or_none()
    return None if vector is None else [float(value) for value in vector]


async def related_items(
    db: AsyncSession,
    effort: EffortSource,
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    task_id: uuid.UUID,
) -> RelatedItems:
    vector = await task_vector(db, task_id)
    if vector is None:
        return RelatedItems(indexed=False, tasks=[], documents=[])

    model = settings.embedding_model_id
    [similar] = await similar_tasks(
        db,
        [vector],
        SearchFilters(
            organization_id=organization_id,
            visible_project_ids=visible_project_ids,
            exclude_task_ids=[task_id],
        ),
        embedding_model=model,
        limit=settings.related_tasks_limit,
    )
    similar = [item for item in similar if item.similarity >= settings.related_min_similarity]

    hits = await vector_search(
        db,
        vector,
        SearchFilters(
            organization_id=organization_id,
            visible_project_ids=visible_project_ids,
            source_types=[SourceType.DOCUMENT],
        ),
        embedding_model=model,
        limit=settings.related_documents_limit * 3,
    )
    best: dict[uuid.UUID, float] = {}
    for hit in hits:
        if hit.document_id is None or hit.similarity < settings.related_min_similarity:
            continue
        best[hit.document_id] = max(best.get(hit.document_id, 0.0), hit.similarity)
    ranked = sorted(best.items(), key=lambda pair: pair[1], reverse=True)
    ranked = ranked[: settings.related_documents_limit]

    documents_by_id = {}
    project_info = {}
    task_keys = {}
    if ranked:
        rows = await db.execute(
            select(
                Document.document_id, Document.title, Document.project_id, Document.task_id
            ).where(Document.document_id.in_([document_id for document_id, _ in ranked]))
        )
        documents_by_id = {row.document_id: row for row in rows.all()}
        project_ids = {doc.project_id for doc in documents_by_id.values() if doc.project_id}
        task_ids = {doc.task_id for doc in documents_by_id.values() if doc.task_id}
        if project_ids:
            rows = await db.execute(
                select(projects.c.project_id, projects.c.key, projects.c.name).where(
                    projects.c.project_id.in_(project_ids)
                )
            )
            project_info = {row.project_id: row for row in rows.all()}
        if task_ids:
            rows = await db.execute(
                select(tasks.c.task_id, projects.c.key, tasks.c.number)
                .join(projects, projects.c.project_id == tasks.c.project_id)
                .where(tasks.c.task_id.in_(task_ids))
            )
            task_keys = {row.task_id: f"{row.key}-{row.number}" for row in rows.all()}

    # End the read transaction before calling domain-api
    await db.rollback()

    efforts = {}
    if similar:
        items = await effort.task_effort(
            organization_id,
            visible_project_ids,
            [item.task_id for item in similar],
        )
        efforts = {item["task_id"]: item for item in items}

    tasks = []
    for item in similar:
        info = efforts.get(item.task_id)
        if info is None:
            continue
        tasks.append(
            RelatedTask(
                task_id=item.task_id,
                key=info["key"],
                title=info["title"],
                project_id=item.project_id,
                project_key=info["project_key"],
                project_name=info["project_name"],
                status_category=info["status_category"],
                similarity=round(item.similarity, 4),
            )
        )

    documents = []
    for document_id, similarity in ranked:
        doc = documents_by_id.get(document_id)
        if doc is None:
            continue
        project = project_info.get(doc.project_id)
        documents.append(
            RelatedDocument(
                document_id=document_id,
                title=doc.title,
                project_id=doc.project_id,
                project_key=project.key if project else None,
                project_name=project.name if project else None,
                task_key=task_keys.get(doc.task_id) if doc.task_id else None,
                similarity=round(similarity, 4),
            )
        )
    return RelatedItems(indexed=True, tasks=tasks, documents=documents)
