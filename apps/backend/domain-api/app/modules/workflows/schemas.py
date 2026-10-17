import datetime
import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from .models import StatusCategory

StatusName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]


class StatusRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status_id: uuid.UUID
    name: str
    category: StatusCategory
    position: int
    is_initial: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime


class WorkflowStatusRead(StatusRead):
    """A status in the workflow, with the number of tasks currently in it."""

    task_count: int


class TransitionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_status_id: uuid.UUID
    to_status_id: uuid.UUID


class WorkflowRead(BaseModel):
    """Statuses of the project (in order) and the allowed changes between them."""

    statuses: list[WorkflowStatusRead]
    transitions: list[TransitionRead]


class StatusCreate(BaseModel):
    """A new status, added at the end of the workflow.

    ``connect_all``: allow moving between it and every existing status (both ways).
    Otherwise it starts without transitions.
    """

    name: StatusName
    category: StatusCategory
    is_initial: bool = False
    connect_all: bool = True


class StatusUpdate(BaseModel):
    """Partial update. ``is_initial`` only accepts true: making another status initial
    is how the current one stops being it."""

    name: StatusName | None = None
    category: StatusCategory | None = None
    is_initial: bool | None = None

    @field_validator("name", "category")
    @classmethod
    def not_null(cls, value: object) -> object:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("is_initial")
    @classmethod
    def only_true(cls, value: bool | None) -> bool:
        if value is not True:
            raise ValueError("can only be set to true: make another status initial instead")
        return value


class StatusOrder(BaseModel):
    """Every status of the project, in the new order."""

    status_ids: list[uuid.UUID]


class TransitionInput(BaseModel):
    from_status_id: uuid.UUID
    to_status_id: uuid.UUID


class TransitionsReplace(BaseModel):
    """The complete set of allowed transitions (replaces the current one)."""

    transitions: list[TransitionInput]
