import datetime
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, field_validator

from app.modules.tasks.models import TaskType

from .models import MAX_ENTRY_MINUTES

# A blank comment is stored as NULL
EntryComment = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=500),
    AfterValidator(lambda value: value or None),
]
EntryMinutes = Annotated[int, Field(gt=0, le=MAX_ENTRY_MINUTES)]


class TimeEntryUserRead(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str | None


class TimeEntryTaskRead(BaseModel):
    """The task the entry was logged on (the item itself or one of its subtasks)."""

    task_id: uuid.UUID
    number: int
    identifier: str
    type: TaskType
    title: str


class TimeEntryRead(BaseModel):
    time_entry_id: uuid.UUID
    task: TimeEntryTaskRead
    user: TimeEntryUserRead
    work_date: datetime.date
    minutes: int
    comment: str | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class TaskTimeRead(BaseModel):
    """Entries of a task and of everything below it (its subtasks; for an epic, its
    tasks and bugs and their subtasks), newest first."""

    entries: list[TimeEntryRead]
    total_minutes: int


class TimeEntryCreate(BaseModel):
    """Time spent by the current user. ``minutes``: 1 minute to 24 hours."""

    work_date: datetime.date
    minutes: EntryMinutes
    comment: EntryComment | None = None


class TimeEntryUpdate(BaseModel):
    """Partial update. ``comment: null`` clears it."""

    work_date: datetime.date | None = None
    minutes: EntryMinutes | None = None
    comment: EntryComment | None = None

    @field_validator("work_date", "minutes")
    @classmethod
    def not_null(cls, value: object) -> object:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("cannot be null")
        return value


# Report


class ReportEpicRead(BaseModel):
    """Time of one epic (``epic`` null: work outside any epic)."""

    epic: TimeEntryTaskRead | None
    # Sum of the estimates of its tasks and bugs (whatever the dates)
    estimate_minutes: int
    # Time logged in the period on its tasks, bugs and subtasks
    logged_minutes: int


class ReportUserRead(BaseModel):
    user: TimeEntryUserRead
    minutes: int


class ReportWeekRead(BaseModel):
    # Monday of the week
    week_start: datetime.date
    minutes: int


class ReportUserWeekRead(BaseModel):
    user: TimeEntryUserRead
    # Monday of the week
    week_start: datetime.date
    minutes: int


class TimeReportRead(BaseModel):
    """Time logged on a project in a period (both ends included; open if omitted)."""

    date_from: datetime.date | None
    date_to: datetime.date | None
    total_minutes: int
    entry_count: int
    # Estimates of every task and bug of the project (whatever the dates)
    estimate_minutes: int
    # Time logged in the period on estimated tasks/bugs, to compare with their estimate
    logged_on_estimated_minutes: int
    by_epic: list[ReportEpicRead]
    by_user: list[ReportUserRead]
    # Every week of the period (or between the first and the last entry), even empty
    by_week: list[ReportWeekRead]
    # Time of each person in each week with entries (the other weeks are left out)
    by_user_week: list[ReportUserWeekRead]
