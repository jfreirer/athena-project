import uuid
from typing import Literal

from pydantic import BaseModel

from app.modules.estimates.schemas import MinutesRange

# Estimate outside the range of the similar finished tasks: below it, or above it
Direction = Literal["below", "above"]


class TaskEstimateReview(BaseModel):
    # Only finished tasks with an estimate are reviewed
    reviewable: bool
    # Why it is not reviewed (null: it is, see ``flagged``)
    reason: Literal["not_finished", "not_indexed", "not_enough_references"] | None
    estimate_minutes: int | None
    actual_minutes: int | None
    # Real time of the similar finished tasks (their range)
    range: MinutesRange | None
    flagged: bool
    direction: Direction | None


class FlaggedTask(BaseModel):
    task_id: uuid.UUID
    # ATH-12
    key: str
    title: str
    project_id: uuid.UUID
    project_name: str
    estimate_minutes: int
    actual_minutes: int
    range: MinutesRange
    direction: Direction


class ProjectEstimateReview(BaseModel):
    # Finished tasks with an estimate that were checked (the most recent ones)
    checked: int
    # Estimated outside the range of similar finished tasks, the farthest first
    flagged: list[FlaggedTask]
