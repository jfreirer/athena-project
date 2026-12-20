"""Estimate review: a finished task whose estimate falls outside the range of the real
time of its similar finished tasks. Uses the vectors already stored (no embedding call)."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.estimates.effort import EffortSource
from app.modules.estimates.service import Draft, suggest_from_vectors
from app.modules.related.service import task_vector

from .schemas import FlaggedTask, ProjectEstimateReview, TaskEstimateReview

DONE = "done"


def _direction(estimate: int, low: int, high: int):
    if estimate < low:
        return "below"
    if estimate > high:
        return "above"
    return None


async def _suggestions(
    db: AsyncSession,
    effort: EffortSource,
    items: Sequence[dict[str, Any]],
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    project_id: uuid.UUID,
) -> dict[uuid.UUID, Any]:
    """The suggestion of each item that has a stored vector (by task id)."""
    pairs = []
    for item in items:
        vector = await task_vector(db, item["task_id"])
        if vector is not None:
            pairs.append((item, vector))
    if not pairs:
        return {}
    drafts = [
        Draft(type=item["type"], title=item["title"], task_id=item["task_id"]) for item, _ in pairs
    ]
    suggestions = await suggest_from_vectors(
        db,
        effort,
        drafts,
        [vector for _, vector in pairs],
        organization_id=organization_id,
        visible_project_ids=visible_project_ids,
        project_id=project_id,
        embedding_model=settings.embedding_model_id,
    )
    return {item["task_id"]: suggestion for (item, _), suggestion in zip(pairs, suggestions, strict=True)}


async def review_task(
    db: AsyncSession,
    effort: EffortSource,
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    project_id: uuid.UUID,
    task_id: uuid.UUID,
) -> TaskEstimateReview:
    rows = await effort.task_effort(organization_id, visible_project_ids, [task_id])
    item = next((row for row in rows if row["project_id"] == project_id), None)
    if item is None or item["status_category"] != DONE or item["estimate_minutes"] is None:
        return TaskEstimateReview(
            reviewable=False,
            reason="not_finished",
            estimate_minutes=item["estimate_minutes"] if item else None,
            actual_minutes=item["actual_minutes"] if item else None,
            range=None,
            flagged=False,
            direction=None,
        )
    suggestion = (
        await _suggestions(
            db,
            effort,
            [item],
            organization_id=organization_id,
            visible_project_ids=visible_project_ids,
            project_id=project_id,
        )
    ).get(task_id)
    if suggestion is None:
        return TaskEstimateReview(
            reviewable=False,
            reason="not_indexed",
            estimate_minutes=item["estimate_minutes"],
            actual_minutes=item["actual_minutes"],
            range=None,
            flagged=False,
            direction=None,
        )
    if suggestion.reason is not None or suggestion.range is None:
        return TaskEstimateReview(
            reviewable=False,
            reason="not_enough_references",
            estimate_minutes=item["estimate_minutes"],
            actual_minutes=item["actual_minutes"],
            range=None,
            flagged=False,
            direction=None,
        )
    direction = _direction(item["estimate_minutes"], suggestion.range.min, suggestion.range.max)
    return TaskEstimateReview(
        reviewable=True,
        reason=None,
        estimate_minutes=item["estimate_minutes"],
        actual_minutes=item["actual_minutes"],
        range=suggestion.range,
        flagged=direction is not None,
        direction=direction,
    )


async def review_project(
    db: AsyncSession,
    effort: EffortSource,
    finished,
    *,
    organization_id: uuid.UUID,
    visible_project_ids: Sequence[uuid.UUID],
    project_id: uuid.UUID,
    limit: int,
) -> ProjectEstimateReview:
    items = [
        item
        for item in await finished.finished_estimates(organization_id, project_id, limit)
        if item["project_id"] in set(visible_project_ids)
    ]
    suggestions = await _suggestions(
        db,
        effort,
        items,
        organization_id=organization_id,
        visible_project_ids=visible_project_ids,
        project_id=project_id,
    )
    flagged = []
    for item in items:
        suggestion = suggestions.get(item["task_id"])
        if suggestion is None or suggestion.reason is not None or suggestion.range is None:
            continue
        estimate = item["estimate_minutes"]
        direction = _direction(estimate, suggestion.range.min, suggestion.range.max)
        if direction is None:
            continue
        flagged.append(
            (
                # How far outside the range it is, relative to the range (the farthest first)
                abs(estimate - (suggestion.range.min if direction == "below" else suggestion.range.max))
                / max(suggestion.range.max, 1),
                FlaggedTask(
                    task_id=item["task_id"],
                    key=item["key"],
                    title=item["title"],
                    project_id=item["project_id"],
                    project_name=item["project_name"],
                    estimate_minutes=estimate,
                    actual_minutes=item["actual_minutes"],
                    range=suggestion.range,
                    direction=direction,
                ),
            )
        )
    flagged.sort(key=lambda pair: pair[0], reverse=True)
    return ProjectEstimateReview(checked=len(suggestions), flagged=[task for _, task in flagged])
