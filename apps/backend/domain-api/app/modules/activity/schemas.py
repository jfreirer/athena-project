import datetime
import uuid
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel

from app.modules.comments.schemas import CommentRead, UserRefRead

from .models import TaskEventKind


class ActivityFilter(StrEnum):
    ALL = "all"
    COMMENTS = "comments"
    HISTORY = "history"


class TaskEventRead(BaseModel):
    event_id: uuid.UUID
    kind: TaskEventKind
    # See TaskEventKind: {"field", "from", "to", "reason"?} or {"type", "title"}
    data: dict[str, Any]
    actor: UserRefRead
    created_at: datetime.datetime


class ActivityItemRead(BaseModel):
    """A comment or a history event (exactly one of them is set)."""

    type: Literal["comment", "event"]
    created_at: datetime.datetime
    comment: CommentRead | None = None
    event: TaskEventRead | None = None
