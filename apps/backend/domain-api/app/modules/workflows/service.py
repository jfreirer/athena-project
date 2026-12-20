from app.modules.projects.models import Project

from .repository import WorkflowRepository
from .schemas import TransitionRead, WorkflowRead, WorkflowStatusRead
from .statuses import STATUSES, is_transition_allowed


class WorkflowService:
    """The workflow shared by every project: fixed statuses and transitions.

    Only reads: nobody changes the workflow. Projects only differ in their tasks.
    """

    def __init__(self, db):
        self.repository = WorkflowRepository(db)

    async def get_workflow(self, project: Project) -> WorkflowRead:
        counts = await self.repository.count_tasks_by_status(project.project_id)
        return WorkflowRead(
            statuses=[
                WorkflowStatusRead(
                    status_id=status,
                    name=info.name,
                    category=info.category,
                    position=info.position,
                    is_initial=info.is_initial,
                    task_count=counts.get(status, 0),
                )
                for status, info in STATUSES.items()
            ],
            transitions=[
                TransitionRead(from_status_id=from_status, to_status_id=to_status)
                for from_status in STATUSES
                for to_status in STATUSES
                if is_transition_allowed(from_status, to_status)
            ],
        )
