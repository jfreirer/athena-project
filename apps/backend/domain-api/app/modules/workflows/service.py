import itertools
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.recorder import record_status_moves
from app.modules.projects.models import Project

from .exceptions import (
    InitialStatusRequired,
    InvalidWorkflowChange,
    StatusInUse,
    StatusNameAlreadyExists,
    StatusNotFound,
)
from .models import DEFAULT_STATUSES, WorkflowStatus, WorkflowTransition
from .repository import WorkflowRepository
from .schemas import (
    StatusCreate,
    StatusRead,
    StatusUpdate,
    TransitionInput,
    TransitionRead,
    WorkflowRead,
    WorkflowStatusRead,
)


def _all_pairs(status_ids: list[uuid.UUID]) -> list[tuple[uuid.UUID, uuid.UUID]]:
    return [(a, b) for a, b in itertools.permutations(status_ids, 2)]


class WorkflowService:
    """Statuses and transitions of one project (its workflow).

    The caller has already checked access to the project (``ProjectContext``).
    Only flushes: the caller commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = WorkflowRepository(db)

    async def create_default_workflow(self, project: Project) -> list[WorkflowStatus]:
        """The statuses of a new project (DEFAULT_STATUSES), every one reachable from
        every other. The first one is the initial status."""
        statuses = [
            WorkflowStatus(
                organization_id=project.organization_id,
                project_id=project.project_id,
                name=name,
                category=category,
                position=position,
                is_initial=position == 0,
            )
            for position, (name, category) in enumerate(DEFAULT_STATUSES)
        ]
        await self.repository.add(*statuses)
        await self.repository.replace_transitions(
            project.project_id,
            project.organization_id,
            _all_pairs([status.status_id for status in statuses]),
        )
        return statuses

    async def get_workflow(self, project: Project) -> WorkflowRead:
        rows = await self.repository.list_statuses_with_task_count(project.project_id)
        transitions = await self.repository.list_transitions(project.project_id)
        return WorkflowRead(
            statuses=[
                WorkflowStatusRead(
                    **StatusRead.model_validate(status).model_dump(), task_count=task_count
                )
                for status, task_count in rows
            ],
            transitions=[TransitionRead.model_validate(t) for t in transitions],
        )

    async def get_status(self, project: Project, status_id: uuid.UUID) -> WorkflowStatus:
        status = await self.repository.get_status(project.project_id, status_id)
        if status is None:
            raise StatusNotFound(status_id)
        return status

    async def get_initial_status(self, project: Project) -> WorkflowStatus:
        status = await self.repository.get_initial_status(project.project_id)
        # Every project has one: created with the project, it can only be replaced
        assert status is not None, f"Project {project.project_id} has no initial status"
        return status

    async def is_transition_allowed(
        self, project: Project, from_status_id: uuid.UUID, to_status_id: uuid.UUID
    ) -> bool:
        return await self.repository.transition_exists(
            project.project_id, from_status_id, to_status_id
        )

    # Statuses

    async def _ensure_unique_name(
        self, project: Project, name: str, exclude: uuid.UUID | None = None
    ) -> None:
        existing = await self.repository.get_status_by_name(project.project_id, name)
        if existing is not None and existing.status_id != exclude:
            raise StatusNameAlreadyExists(name)

    async def create_status(self, project: Project, data: StatusCreate) -> WorkflowStatus:
        await self._ensure_unique_name(project, data.name)
        existing = await self.repository.list_statuses(project.project_id)
        status = WorkflowStatus(
            organization_id=project.organization_id,
            project_id=project.project_id,
            name=data.name,
            category=data.category,
            position=await self.repository.next_position(project.project_id),
            is_initial=False,
        )
        try:
            async with self.db.begin_nested():
                if data.is_initial:
                    await self.repository.unset_initial(project.project_id)
                    status.is_initial = True
                await self.repository.add(status)
                if data.connect_all:
                    await self.repository.add(
                        *(
                            WorkflowTransition(
                                organization_id=project.organization_id,
                                project_id=project.project_id,
                                from_status_id=from_id,
                                to_status_id=to_id,
                            )
                            for other in existing
                            for from_id, to_id in (
                                (other.status_id, status.status_id),
                                (status.status_id, other.status_id),
                            )
                        )
                    )
        except IntegrityError as exc:
            raise StatusNameAlreadyExists(data.name) from exc
        await self.db.refresh(status)
        return status

    async def update_status(
        self, project: Project, status_id: uuid.UUID, data: StatusUpdate
    ) -> WorkflowStatus:
        status = await self.get_status(project, status_id)
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(status, field) != value
        }
        if not changes:
            return status
        if "name" in changes:
            await self._ensure_unique_name(project, changes["name"], exclude=status.status_id)

        try:
            async with self.db.begin_nested():
                if changes.get("is_initial"):
                    await self.repository.unset_initial(project.project_id)
                for field, value in changes.items():
                    setattr(status, field, value)
                await self.db.flush()
        except IntegrityError as exc:
            raise StatusNameAlreadyExists(changes.get("name", status.name)) from exc
        await self.db.refresh(status)
        return status

    async def reorder_statuses(self, project: Project, status_ids: list[uuid.UUID]) -> None:
        statuses = await self.repository.list_statuses(project.project_id)
        by_id = {status.status_id: status for status in statuses}
        if len(status_ids) != len(set(status_ids)) or set(status_ids) != set(by_id):
            raise InvalidWorkflowChange("The order must list every status of the project once")
        for position, status_id in enumerate(status_ids):
            by_id[status_id].position = position
        await self.db.flush()

    async def delete_status(
        self,
        project: Project,
        status_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        move_tasks_to: uuid.UUID | None = None,
    ) -> None:
        """Deletes a status and its transitions. Its tasks must be moved to another
        status first (``move_tasks_to``); the initial status cannot be deleted."""
        status = await self.get_status(project, status_id)
        if status.is_initial:
            raise InitialStatusRequired()

        task_count = await self.repository.count_tasks(project.project_id, status_id)
        if task_count:
            if move_tasks_to is None:
                raise StatusInUse(task_count)
            if move_tasks_to == status_id:
                raise InvalidWorkflowChange("Tasks cannot be moved to the status being deleted")
            target = await self.repository.get_status(project.project_id, move_tasks_to)
            if target is None:
                raise InvalidWorkflowChange("The status to move the tasks to does not exist")
            # The status change of each task goes to its history
            await record_status_moves(
                self.db, project.project_id, status_id, move_tasks_to, actor_id
            )
            await self.repository.move_tasks(project.project_id, status_id, move_tasks_to, actor_id)

        try:
            async with self.db.begin_nested():
                await self.repository.delete_status(status)
        except IntegrityError as exc:
            # A task was moved into this status meanwhile
            count = await self.repository.count_tasks(project.project_id, status_id)
            raise StatusInUse(count) from exc

    # Transitions

    async def replace_transitions(
        self, project: Project, transitions: list[TransitionInput]
    ) -> list[TransitionRead]:
        statuses = await self.repository.list_statuses(project.project_id)
        status_ids = {status.status_id for status in statuses}
        pairs: dict[tuple[uuid.UUID, uuid.UUID], None] = {}
        for transition in transitions:
            pair = (transition.from_status_id, transition.to_status_id)
            if pair[0] == pair[1]:
                raise InvalidWorkflowChange("A transition must connect two different statuses")
            if not set(pair) <= status_ids:
                raise InvalidWorkflowChange("Every transition must use statuses of this project")
            pairs[pair] = None  # dedupe, keep order
        await self.repository.replace_transitions(
            project.project_id, project.organization_id, pairs.keys()
        )
        return [TransitionRead(from_status_id=a, to_status_id=b) for a, b in pairs]
