import uuid
from enum import StrEnum

from pydantic import BaseModel

from app.modules.projects.models import ProjectRole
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
