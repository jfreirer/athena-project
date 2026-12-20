import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20000)]


class AssigneeSuggestionRequest(BaseModel):
    """The draft of a task or bug (not saved yet, or being edited)."""

    type: Literal["task", "bug"]
    title: Title
    description: LongText | None = None
    # When editing: the task itself is never a reference
    task_id: uuid.UUID | None = None


class SimilarFinishedTask(BaseModel):
    task_id: uuid.UUID
    project_id: uuid.UUID
    # ATH-123
    key: str
    title: str
    similarity: float


class AssigneeCandidate(BaseModel):
    user_id: uuid.UUID
    name: str
    # Similar finished tasks this person had (the ones listed are the closest)
    similar_tasks: int
    references: list[SimilarFinishedTask]


class AssigneeSuggestion(BaseModel):
    # Most likely first; empty when no similar finished task has an assignee
    candidates: list[AssigneeCandidate]
