import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.models import Task

from .statuses import TaskStatus


class WorkflowRepository:
    """Data access for the tasks of the workflow statuses. Never commits."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def count_tasks_by_status(self, project_id: uuid.UUID) -> dict[TaskStatus, int]:
        result = await self.db.execute(
            select(Task.status_id, func.count())
            .where(Task.project_id == project_id)
            .group_by(Task.status_id)
        )
        return dict(result.all())
