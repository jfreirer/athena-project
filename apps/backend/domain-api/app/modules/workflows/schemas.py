from pydantic import BaseModel

from .statuses import StatusCategory, TaskStatus


class WorkflowStatusRead(BaseModel):
    """A status of the workflow, with the number of tasks of the project in it."""

    status_id: TaskStatus
    name: str
    category: StatusCategory
    position: int
    is_initial: bool
    task_count: int


class TransitionRead(BaseModel):
    from_status_id: TaskStatus
    to_status_id: TaskStatus


class WorkflowRead(BaseModel):
    """Statuses in order and the allowed changes between them."""

    statuses: list[WorkflowStatusRead]
    transitions: list[TransitionRead]
