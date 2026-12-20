"""The workflow: the statuses every task moves through. The same for every project.

Fixed in code, nobody changes them. A task stores the code of its status (``TaskStatus``).
"""

from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import ColumnElement, case


class StatusCategory(StrEnum):
    """What a status means, whatever its name. The rest of the app relies on it:

    - todo: not started.
    - in_progress: being worked on (in progress, in review, blocked...).
    - done: finished. Counts as done in the progress of epics and tasks, and a
      done task is never overdue.
    """

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"


@dataclass(frozen=True, slots=True)
class StatusInfo:
    name: str
    category: StatusCategory
    # Order of the board columns and of the status lists
    position: int
    # New tasks start here
    is_initial: bool = False


# In board order
STATUSES: dict[TaskStatus, StatusInfo] = {
    TaskStatus.TODO: StatusInfo("Por hacer", StatusCategory.TODO, 0, is_initial=True),
    TaskStatus.IN_PROGRESS: StatusInfo("En curso", StatusCategory.IN_PROGRESS, 1),
    TaskStatus.IN_REVIEW: StatusInfo("En revisión", StatusCategory.IN_PROGRESS, 2),
    TaskStatus.DONE: StatusInfo("Hecho", StatusCategory.DONE, 3),
}

INITIAL_STATUS = next(status for status, info in STATUSES.items() if info.is_initial)


def is_transition_allowed(from_status: TaskStatus, to_status: TaskStatus) -> bool:
    """Every status can move to every other one."""
    return from_status != to_status


def category_of(status_id: ColumnElement) -> ColumnElement:
    """SQL: the category of the status stored in ``status_id``."""
    return case({status: info.category for status, info in STATUSES.items()}, value=status_id)


def position_of(status_id: ColumnElement) -> ColumnElement:
    """SQL: the board position of the status stored in ``status_id``."""
    return case({status: info.position for status, info in STATUSES.items()}, value=status_id)
