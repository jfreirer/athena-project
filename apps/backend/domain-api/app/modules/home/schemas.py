import datetime
import uuid
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from app.modules.activity.schemas import TaskEventRead
from app.modules.comments.schemas import CommentRead
from app.modules.projects.models import ProjectRole
from app.modules.tasks.models import TaskType
from app.modules.tasks.schemas import TaskRead

# "Upcoming" means due today or in the next 7 days
UPCOMING_DAYS = 7


class DueFilter(StrEnum):
    """Due date of the tasks of the home page (only unfinished tasks)."""

    OVERDUE = "overdue"
    UPCOMING = "upcoming"


class ProjectRefRead(BaseModel):
    project_id: uuid.UUID
    key: str
    name: str


class TaskRefRead(BaseModel):
    task_id: uuid.UUID
    number: int
    # <project key>-<number>, e.g. ATH-12
    identifier: str
    type: TaskType
    title: str


class HomeSummaryRead(BaseModel):
    """Figures of the current user in the active organization."""

    # Assigned to the user and not done
    open_tasks: int
    in_progress_tasks: int
    # Not done and past their due date
    overdue_tasks: int
    # Not done and due today or in the next 7 days
    upcoming_tasks: int
    # Projects the user is a member of
    projects: int
    # Time logged by the user this week (Monday to Sunday) and the previous one, in minutes
    logged_minutes_week: int
    logged_minutes_prev_week: int
    week_start: datetime.date


class HomeTaskRead(TaskRead):
    """A task assigned to the user, with the project it belongs to."""

    project: ProjectRefRead
    # Role of the user in the project (decides whether they can edit the task)
    project_role: ProjectRole | None


class HomeProjectRead(BaseModel):
    """A project the user is a member of, with its progress."""

    project_id: uuid.UUID
    key: str
    name: str
    description: str | None
    role: ProjectRole | None
    member_count: int
    # Tasks and bugs of the project, and those in a status of category done
    total_tasks: int
    done_tasks: int
    # Assigned to the user and not done
    my_open_tasks: int


class HomeActivityRead(BaseModel):
    """A comment or a history event somewhere in the projects the user can see."""

    type: Literal["comment", "event"]
    created_at: datetime.datetime
    project: ProjectRefRead
    # Null: a comment on the project itself
    task: TaskRefRead | None
    comment: CommentRead | None = None
    event: TaskEventRead | None = None
