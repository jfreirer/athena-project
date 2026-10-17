import uuid
from collections.abc import Iterable, Sequence

from sqlalchemy import Row, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.models import Task

from .models import WorkflowStatus, WorkflowTransition


class WorkflowRepository:
    """Data access for the statuses and transitions of a project. Never commits."""

    def __init__(self, db: AsyncSession):
        self.db = db

    # Statuses

    async def list_statuses_with_task_count(
        self, project_id: uuid.UUID
    ) -> Sequence[Row[tuple[WorkflowStatus, int]]]:
        task_count = (
            select(func.count())
            .where(Task.project_id == project_id, Task.status_id == WorkflowStatus.status_id)
            .scalar_subquery()
        )
        result = await self.db.execute(
            select(WorkflowStatus, task_count)
            .where(WorkflowStatus.project_id == project_id)
            .order_by(WorkflowStatus.position, WorkflowStatus.created_at, WorkflowStatus.status_id)
        )
        return result.all()

    async def list_statuses(self, project_id: uuid.UUID) -> Sequence[WorkflowStatus]:
        result = await self.db.execute(
            select(WorkflowStatus)
            .where(WorkflowStatus.project_id == project_id)
            .order_by(WorkflowStatus.position, WorkflowStatus.created_at, WorkflowStatus.status_id)
        )
        return result.scalars().all()

    async def get_status(self, project_id: uuid.UUID, status_id: uuid.UUID) -> WorkflowStatus | None:
        result = await self.db.execute(
            select(WorkflowStatus).where(
                WorkflowStatus.project_id == project_id, WorkflowStatus.status_id == status_id
            )
        )
        return result.scalar_one_or_none()

    async def get_status_by_name(self, project_id: uuid.UUID, name: str) -> WorkflowStatus | None:
        """Case-insensitive lookup, consistent with uq_workflow_statuses_project_name."""
        result = await self.db.execute(
            select(WorkflowStatus).where(
                WorkflowStatus.project_id == project_id,
                func.lower(WorkflowStatus.name) == name.lower(),
            )
        )
        return result.scalar_one_or_none()

    async def get_initial_status(self, project_id: uuid.UUID) -> WorkflowStatus | None:
        result = await self.db.execute(
            select(WorkflowStatus).where(
                WorkflowStatus.project_id == project_id, WorkflowStatus.is_initial
            )
        )
        return result.scalar_one_or_none()

    async def next_position(self, project_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.coalesce(func.max(WorkflowStatus.position) + 1, 0)).where(
                WorkflowStatus.project_id == project_id
            )
        )
        return result.scalar_one()

    async def unset_initial(self, project_id: uuid.UUID) -> None:
        await self.db.execute(
            update(WorkflowStatus)
            .where(WorkflowStatus.project_id == project_id, WorkflowStatus.is_initial)
            .values(is_initial=False)
        )

    async def add(self, *rows: WorkflowStatus | WorkflowTransition) -> None:
        self.db.add_all(rows)
        await self.db.flush()

    async def delete_status(self, status: WorkflowStatus) -> None:
        # Its transitions are removed by the database (ON DELETE CASCADE)
        await self.db.delete(status)
        await self.db.flush()

    # Tasks in a status

    async def count_tasks(self, project_id: uuid.UUID, status_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count()).where(Task.project_id == project_id, Task.status_id == status_id)
        )
        return result.scalar_one()

    async def move_tasks(
        self,
        project_id: uuid.UUID,
        from_status_id: uuid.UUID,
        to_status_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        await self.db.execute(
            update(Task)
            .where(Task.project_id == project_id, Task.status_id == from_status_id)
            .values(status_id=to_status_id, updated_by=actor_id)
        )

    # Transitions

    async def list_transitions(self, project_id: uuid.UUID) -> Sequence[WorkflowTransition]:
        result = await self.db.execute(
            select(WorkflowTransition)
            .where(WorkflowTransition.project_id == project_id)
            .order_by(WorkflowTransition.from_status_id, WorkflowTransition.to_status_id)
        )
        return result.scalars().all()

    async def transition_exists(
        self, project_id: uuid.UUID, from_status_id: uuid.UUID, to_status_id: uuid.UUID
    ) -> bool:
        result = await self.db.execute(
            select(
                select(WorkflowTransition.transition_id)
                .where(
                    WorkflowTransition.project_id == project_id,
                    WorkflowTransition.from_status_id == from_status_id,
                    WorkflowTransition.to_status_id == to_status_id,
                )
                .exists()
            )
        )
        return result.scalar_one()

    async def replace_transitions(
        self,
        project_id: uuid.UUID,
        organization_id: uuid.UUID,
        pairs: Iterable[tuple[uuid.UUID, uuid.UUID]],
    ) -> None:
        await self.db.execute(
            delete(WorkflowTransition).where(WorkflowTransition.project_id == project_id)
        )
        await self.add(
            *(
                WorkflowTransition(
                    organization_id=organization_id,
                    project_id=project_id,
                    from_status_id=from_id,
                    to_status_id=to_id,
                )
                for from_id, to_id in pairs
            )
        )
