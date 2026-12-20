import datetime
import uuid
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.modules.workflows.statuses import STATUSES, StatusCategory, TaskStatus

from .models import BugResolution, BugSeverity, TaskPriority, TaskType

TaskTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


def _optional_text(max_length: int):
    """Stripped text; blank is stored as NULL."""
    return Annotated[
        str,
        StringConstraints(strip_whitespace=True, max_length=max_length),
        AfterValidator(lambda value: value or None),
    ]


TaskDescription = _optional_text(20000)
StepsToReproduce = _optional_text(20000)
Environment = _optional_text(255)
AffectedVersion = _optional_text(50)
RootCause = _optional_text(10000)
ResolutionSummary = _optional_text(10000)
FixedInVersion = _optional_text(50)
# Up to 10.000 hours
EstimateMinutes = Annotated[int, Field(gt=0, le=600_000)]


class TaskUserRead(BaseModel):
    """Public data of the assignee."""

    user_id: uuid.UUID
    email: str
    full_name: str | None


class TaskStatusRead(BaseModel):
    """The workflow status of a task."""

    status_id: TaskStatus
    name: str
    category: StatusCategory

    @classmethod
    def of(cls, status_id: TaskStatus) -> "TaskStatusRead":
        info = STATUSES[status_id]
        return cls(status_id=status_id, name=info.name, category=info.category)


class TaskParentRead(BaseModel):
    """The epic of a task or bug, or the task/bug of a subtask."""

    task_id: uuid.UUID
    number: int
    # <project key>-<number>, e.g. ATH-3
    identifier: str
    type: TaskType
    title: str
    status: TaskStatusRead


class BugDetailsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    severity: BugSeverity
    steps_to_reproduce: str | None
    environment: str | None
    affected_version: str | None
    # How it was resolved (all null: not documented)
    resolution: BugResolution | None
    root_cause: str | None
    resolution_summary: str | None
    fixed_in_version: str | None


class TaskRead(BaseModel):
    task_id: uuid.UUID
    project_id: uuid.UUID
    number: int
    # <project key>-<number>, e.g. ATH-12
    identifier: str
    type: TaskType
    title: str
    description: str | None
    status: TaskStatusRead
    priority: TaskPriority
    due_date: datetime.date | None
    parent: TaskParentRead | None
    assignee: TaskUserRead | None
    # Only for bugs (null for any other type)
    bug: BugDetailsRead | None
    # Direct children: tasks/bugs of an epic, subtasks of a task/bug (0 for subtasks)
    child_count: int
    # Children in a status of category done
    done_child_count: int
    # Initial estimate in minutes (tasks and bugs only; null: not estimated)
    estimate_minutes: int | None
    # Estimate of the item: its own, or for an epic the sum of its tasks and bugs
    total_estimate_minutes: int | None
    # Time logged on the item and everything below it (subtasks; an epic's tasks, bugs...)
    logged_minutes: int
    # Comments on the item itself
    comment_count: int
    # Audit: user_id of the reporter / last editor. null = unknown
    created_by: uuid.UUID | None
    updated_by: uuid.UUID | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class BugDetailsInput(BaseModel):
    severity: BugSeverity = BugSeverity.MAJOR
    steps_to_reproduce: StepsToReproduce | None = None
    environment: Environment | None = None
    affected_version: AffectedVersion | None = None
    resolution: BugResolution | None = None
    root_cause: RootCause | None = None
    resolution_summary: ResolutionSummary | None = None
    fixed_in_version: FixedInVersion | None = None


class BugDetailsUpdate(BaseModel):
    """Partial update of the bug data. ``null`` clears the text fields."""

    severity: BugSeverity | None = None
    steps_to_reproduce: StepsToReproduce | None = None
    environment: Environment | None = None
    affected_version: AffectedVersion | None = None
    # How it was resolved; null clears it
    resolution: BugResolution | None = None
    root_cause: RootCause | None = None
    resolution_summary: ResolutionSummary | None = None
    fixed_in_version: FixedInVersion | None = None

    @field_validator("severity")
    @classmethod
    def severity_not_null(cls, value: BugSeverity | None) -> BugSeverity:
        if value is None:
            raise ValueError("cannot be null")
        return value


class TaskSort(StrEnum):
    """Fields the task listing can be sorted by (ties: by number)."""

    NUMBER = "number"
    TITLE = "title"
    TYPE = "type"
    STATUS = "status"  # workflow order (board columns)
    PRIORITY = "priority"  # low < medium < high < urgent
    ASSIGNEE = "assignee"  # name or email; unassigned always last
    DUE_DATE = "due_date"  # without date always last
    LOGGED = "logged"  # time logged on it and below it
    ESTIMATE = "estimate"  # its estimate (epics: their children's); without one last


class TaskCreate(BaseModel):
    """A new work item. Its number is assigned by the project.

    ``status_id``: a status of the project's workflow; by default its initial status.
    ``parent_number``: number of the epic (for a task or bug, optional) or of the
    task/bug (for a subtask, required) in the same project. An epic has no parent.
    ``assignee_id``: must be a member of the project.
    ``bug``: only for bugs (defaults apply if omitted).
    """

    type: TaskType = TaskType.TASK
    title: TaskTitle
    description: TaskDescription | None = None
    status_id: TaskStatus | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: datetime.date | None = None
    parent_number: int | None = None
    assignee_id: uuid.UUID | None = None
    # Tasks and bugs only
    estimate_minutes: EstimateMinutes | None = None
    bug: BugDetailsInput | None = None


class TaskUpdate(BaseModel):
    """Partial update: only the fields sent are changed.

    ``status_id`` must be reachable from the current status through a transition of
    the workflow. ``null`` clears description, due_date, assignee_id and
    parent_number (moves a task out of its epic; a subtask always needs a parent).
    ``bug`` (only for bugs) is itself a partial update. Type and number are fixed.
    """

    title: TaskTitle | None = None
    description: TaskDescription | None = None
    status_id: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: datetime.date | None = None
    parent_number: int | None = None
    assignee_id: uuid.UUID | None = None
    # Tasks and bugs only. null clears it
    estimate_minutes: EstimateMinutes | None = None
    bug: BugDetailsUpdate | None = None

    @field_validator("title", "status_id", "priority", "bug")
    @classmethod
    def not_null(cls, value: object) -> object:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("cannot be null")
        return value
