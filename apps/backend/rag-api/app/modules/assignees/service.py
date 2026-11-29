"""Assignee suggestions: who finished the similar work items (index) -> people ranked
by how many of them they finished (domain-api gives the assignees)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.indexing.embeddings import Embedder
from app.modules.indexing.renderers import task_body, task_header
from app.modules.search.service import SearchFilters, similar_tasks

from .schemas import (
    AssigneeCandidate,
    AssigneeSuggestion,
    AssigneeSuggestionRequest,
    SimilarFinishedTask,
)
from .source import AssigneeSource

# Finished tasks listed per person (the closest ones)
MAX_REFERENCES = 3


def draft_text(data: AssigneeSuggestionRequest) -> str:
    """Written like the indexed work items (without key: it does not exist yet)."""
    header = task_header(None, data.type, data.title)
    body = task_body(data.description)
    return f"{header}\n\n{body}" if body else header


@dataclass
class _Person:
    name: str
    references: list[SimilarFinishedTask] = field(default_factory=list)
    count: int = 0


async def suggest_assignees(
    db: AsyncSession,
    embedder: Embedder,
    source: AssigneeSource,
    data: AssigneeSuggestionRequest,
    *,
    organization_id: uuid.UUID,
    project_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
) -> AssigneeSuggestion:
    """Only members of ``project_id`` are suggested: the task is created there.

    Raises EmbeddingError / DomainApiUnavailable / DomainApiError."""
    [vector] = await embedder.embed_queries([draft_text(data)])
    [candidates] = await similar_tasks(
        db,
        [vector],
        SearchFilters(
            organization_id=organization_id,
            visible_project_ids=visible_project_ids,
            task_types=[data.type],
            exclude_task_ids=[data.task_id] if data.task_id else (),
        ),
        embedding_model=embedder.model_id,
        limit=settings.assignee_candidates,
    )
    # Closest first (similar_tasks sorts them); end the read transaction before domain-api
    similar = [c for c in candidates if c.similarity >= settings.assignee_min_similarity]
    await db.rollback()

    items = await source.task_assignees(
        organization_id,
        project_id,
        visible_project_ids,
        sorted({c.task_id for c in similar}, key=str),
    )
    by_task = {item["task_id"]: item for item in items}

    people: dict[uuid.UUID, _Person] = {}
    for candidate in similar:
        item = by_task.get(candidate.task_id)
        # Only finished work items whose assignee is a member of the project
        if (
            item is None
            or item["status_category"] != "done"
            or item["assignee_id"] is None
            or not item["assignee_is_member"]
        ):
            continue
        person = people.setdefault(item["assignee_id"], _Person(name=item["assignee_name"]))
        person.count += 1
        if len(person.references) < MAX_REFERENCES:
            person.references.append(
                SimilarFinishedTask(
                    task_id=candidate.task_id,
                    project_id=candidate.project_id,
                    key=item["key"],
                    title=item["title"],
                    similarity=round(candidate.similarity, 4),
                )
            )

    # Most finished similar tasks first; the closest one breaks ties
    ranked = sorted(
        people.items(),
        key=lambda pair: (pair[1].count, pair[1].references[0].similarity),
        reverse=True,
    )[: settings.assignee_max_suggestions]
    return AssigneeSuggestion(
        candidates=[
            AssigneeCandidate(
                user_id=user_id,
                name=person.name,
                similar_tasks=person.count,
                references=person.references,
            )
            for user_id, person in ranked
        ]
    )
