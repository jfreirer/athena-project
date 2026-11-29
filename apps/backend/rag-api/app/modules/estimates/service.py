"""Estimate suggestions: similar finished work items (index) + their real logged
time (domain-api) -> weighted median and range (calculator)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.indexing.embeddings import Embedder
from app.modules.indexing.renderers import task_body, task_header
from app.modules.search.service import SearchFilters, similar_tasks

from .calculator import Reference, estimate
from .effort import EffortSource
from .schemas import (
    EstimateReference,
    EstimateSuggestion,
    EstimateSuggestionRequest,
    MinutesRange,
)


@dataclass(frozen=True, slots=True)
class Draft:
    type: str
    title: str
    description: str | None = None
    steps_to_reproduce: str | None = None
    environment: str | None = None
    task_id: uuid.UUID | None = None

    @classmethod
    def of(cls, data: EstimateSuggestionRequest) -> "Draft":
        return cls(
            type=data.type,
            title=data.title,
            description=data.description,
            steps_to_reproduce=data.steps_to_reproduce if data.type == "bug" else None,
            environment=data.environment if data.type == "bug" else None,
            task_id=data.task_id,
        )

    def text(self) -> str:
        """Written like the indexed work items (without key: it does not exist yet)."""
        header = task_header(None, self.type, self.title)
        body = task_body(
            self.description,
            steps_to_reproduce=self.steps_to_reproduce,
            environment=self.environment,
        )
        return f"{header}\n\n{body}" if body else header


def not_enough(references: list[EstimateReference]) -> EstimateSuggestion:
    return EstimateSuggestion(
        suggested_minutes=None,
        range=None,
        confidence=None,
        reason="not_enough_references",
        references=references,
    )


def reference_read(reference: Reference) -> EstimateReference:
    return EstimateReference(
        task_id=reference.task_id,
        key=reference.key,
        title=reference.title,
        project_id=reference.project_id,
        project_name=reference.project_name,
        type=reference.type,
        estimate_minutes=reference.estimate_minutes,
        actual_minutes=reference.actual_minutes,
        similarity=round(reference.similarity, 4),
    )


async def suggest_estimates(
    db: AsyncSession,
    embedder: Embedder,
    effort: EffortSource,
    drafts: Sequence[Draft],
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    project_id: uuid.UUID | None,
) -> list[EstimateSuggestion]:
    """One suggestion per draft. ``project_id``: the project of the drafts (its tasks
    weigh more); None for a project that does not exist yet.

    Raises EmbeddingError / DomainApiUnavailable / DomainApiError."""
    if not drafts:
        return []
    vectors = await embedder.embed_queries([draft.text() for draft in drafts])
    return await suggest_from_vectors(
        db,
        effort,
        drafts,
        vectors,
        organization_id=organization_id,
        visible_project_ids=visible_project_ids,
        project_id=project_id,
        embedding_model=embedder.model_id,
    )


async def suggest_from_vectors(
    db: AsyncSession,
    effort: EffortSource,
    drafts: Sequence[Draft],
    vectors: Sequence[Sequence[float]],
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    project_id: uuid.UUID | None,
    embedding_model: str,
) -> list[EstimateSuggestion]:
    """Like ``suggest_estimates`` with the vectors already computed: a stored vector of a
    task costs no embedding call (used by the estimate review)."""
    if not drafts:
        return []
    candidates_per_draft = []
    for draft, vector in zip(drafts, vectors, strict=True):
        [candidates] = await similar_tasks(
            db,
            [vector],
            SearchFilters(
                organization_id=organization_id,
                visible_project_ids=visible_project_ids,
                task_types=[draft.type],
                exclude_task_ids=[draft.task_id] if draft.task_id else (),
            ),
            embedding_model=embedding_model,
            limit=settings.estimate_candidates,
        )
        candidates_per_draft.append(
            [
                candidate
                for candidate in candidates
                if candidate.similarity >= settings.estimate_min_similarity
            ]
        )
    # End the read transaction before calling domain-api
    await db.rollback()

    task_ids = {
        candidate.task_id for candidates in candidates_per_draft for candidate in candidates
    }
    items = await effort.task_effort(organization_id, visible_project_ids, sorted(task_ids))
    effort_by_task = {item["task_id"]: item for item in items}

    suggestions = []
    for draft, candidates in zip(drafts, candidates_per_draft, strict=True):
        references = []
        for candidate in candidates:
            item = effort_by_task.get(candidate.task_id)
            # Only finished items of the same type with logged time say what it cost
            if (
                item is None
                or item["status_category"] != "done"
                or item["type"] != draft.type
                or item["actual_minutes"] <= 0
            ):
                continue
            boost = (
                settings.estimate_same_project_boost
                if project_id is not None and candidate.project_id == project_id
                else 1.0
            )
            references.append(
                Reference(
                    task_id=candidate.task_id,
                    key=item["key"],
                    title=item["title"],
                    project_id=candidate.project_id,
                    project_name=item["project_name"],
                    type=item["type"],
                    estimate_minutes=item["estimate_minutes"],
                    actual_minutes=item["actual_minutes"],
                    similarity=candidate.similarity,
                    weight=candidate.similarity * boost,
                )
            )
        references.sort(key=lambda reference: reference.weight, reverse=True)
        references = references[: settings.estimate_max_references]
        reads = [reference_read(reference) for reference in references]
        if len(references) < settings.estimate_min_references:
            suggestions.append(not_enough(reads))
            continue
        result = estimate(references)
        suggestions.append(
            EstimateSuggestion(
                suggested_minutes=result.suggested_minutes,
                range=MinutesRange(min=result.min_minutes, max=result.max_minutes),
                confidence=result.confidence,
                reason=None,
                references=reads,
            )
        )
    return suggestions
