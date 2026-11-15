import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from .calculator import Confidence

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)]


class EstimateSuggestionRequest(BaseModel):
    """The draft of a task or bug (not saved yet, or being edited)."""

    type: Literal["task", "bug"]
    title: Title
    description: LongText | None = None
    # Bugs
    steps_to_reproduce: LongText | None = None
    environment: Annotated[str, StringConstraints(max_length=255)] | None = None
    # When editing: the task itself is never a reference
    task_id: uuid.UUID | None = None


class MinutesRange(BaseModel):
    min: int
    max: int


class EstimateReference(BaseModel):
    task_id: uuid.UUID
    # ATH-123
    key: str
    title: str
    project_id: uuid.UUID
    project_name: str
    type: str
    estimate_minutes: int | None
    # Real time logged (with its subtasks)
    actual_minutes: int
    similarity: float


class EstimateSuggestion(BaseModel):
    # Null: not enough similar finished tasks (see ``reason``)
    suggested_minutes: int | None
    range: MinutesRange | None
    confidence: Confidence | None
    reason: Literal["not_enough_references"] | None
    references: list[EstimateReference]
