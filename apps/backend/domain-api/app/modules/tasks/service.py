import uuid

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting
from app.modules.activity.models import TaskEventReason
from app.modules.activity.recorder import ActivityRecorder
from app.modules.projects.models import Project
from app.modules.projects.repository import ProjectRepository
from app.modules.workflows.service import WorkflowService

from .exceptions import (
    AssigneeNotInProject,
    BugDetailsNotAllowed,
    EstimateNotAllowed,
    InvalidTaskParent,
    StatusNotInProject,
    TaskNotFound,
    TransitionNotAllowed,
)
from .models import PARENT_TYPES, BugDetails, Task, TaskType
from .repository import DEFAULT_TASK_SORTING, TaskFilters, TaskRepository, TaskRow
from .schemas import (
    BugDetailsInput,
    BugDetailsRead,
    TaskCreate,
    TaskParentRead,
    TaskRead,
    TaskSort,
    TaskStatusRead,
    TaskUpdate,
    TaskUserRead,
)


# Epics add up their children's estimates; subtasks count in their parent's
ESTIMATED_TYPES = (TaskType.TASK, TaskType.BUG)


def _with_article(task_type: TaskType) -> str:
    return f"an {task_type}" if task_type == TaskType.EPIC else f"a {task_type}"


def _any_of(types: tuple[TaskType, ...]) -> str:
    return " or ".join(_with_article(task_type) for task_type in types)


def task_identifier(project_key: str, number: int) -> str:
    return f"{project_key}-{number}"


def _task_read(project: Project, row: TaskRow) -> TaskRead:
    return task_read(project.key, row)


def task_read(project_key: str, row: TaskRow) -> TaskRead:
    """A listing row as the API returns it (``project_key`` prefixes the identifiers)."""
    (
        task,
        status,
        parent,
        parent_status,
        assignee,
        bug,
        child_count,
        done_child_count,
        logged_minutes,
        total_estimate_minutes,
        comment_count,
    ) = row
    return TaskRead(
        task_id=task.task_id,
        project_id=task.project_id,
        number=task.number,
        identifier=task_identifier(project_key, task.number),
        type=task.type,
        title=task.title,
        description=task.description,
        status=TaskStatusRead.model_validate(status),
        priority=task.priority,
        due_date=task.due_date,
        parent=(
            TaskParentRead(
                task_id=parent.task_id,
                number=parent.number,
                identifier=task_identifier(project_key, parent.number),
                type=parent.type,
                title=parent.title,
                status=TaskStatusRead.model_validate(parent_status),
            )
            if parent is not None
            else None
        ),
        assignee=(
            TaskUserRead(
                user_id=assignee.user_id, email=assignee.email, full_name=assignee.full_name
            )
            if assignee is not None
            else None
        ),
        bug=BugDetailsRead.model_validate(bug) if bug is not None else None,
        child_count=child_count,
        done_child_count=done_child_count,
        estimate_minutes=task.estimate_minutes,
        total_estimate_minutes=total_estimate_minutes,
        logged_minutes=logged_minutes,
        comment_count=comment_count,
        created_by=task.created_by,
        updated_by=task.updated_by,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


class TaskService:
    """Use cases of the epics, tasks, bugs and subtasks of one project.

    The caller has already checked that the project belongs to the active
    organization and that the user may act on it (``ProjectContext``). Tasks are
    addressed by their number in the project. Status changes follow the project's
    workflow. Only flushes: the caller commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = TaskRepository(db)
        self.projects = ProjectRepository(db)
        self.workflow = WorkflowService(db)

    async def list_tasks(
        self,
        project: Project,
        filters: TaskFilters,
        *,
        limit: int,
        offset: int,
        sorting: Sorting[TaskSort] = DEFAULT_TASK_SORTING,
    ) -> tuple[list[TaskRead], int]:
        rows = await self.repository.list(
            project.project_id, filters, limit=limit, offset=offset, sorting=sorting
        )
        total = await self.repository.count(project.project_id, filters)
        return [_task_read(project, row) for row in rows], total

    async def get_task(self, project: Project, number: int) -> TaskRead:
        row = await self.repository.get_row(project.project_id, number)
        if row is None:
            raise TaskNotFound(number)
        return _task_read(project, row)

    async def _resolve_parent(
        self, project: Project, task_type: TaskType, parent_number: int | None
    ) -> Task | None:
        """The parent a task of ``task_type`` would have, checked against the hierarchy:
        epics have no parent, tasks and bugs may belong to an epic, subtasks belong to
        a task or a bug."""
        allowed = PARENT_TYPES[task_type]
        if parent_number is None:
            if task_type == TaskType.SUBTASK:
                raise InvalidTaskParent(f"A subtask must belong to {_any_of(allowed)}")
            return None
        if not allowed:
            raise InvalidTaskParent("An epic cannot have a parent")

        parent = await self.repository.get(project.project_id, parent_number)
        if parent is None:
            raise InvalidTaskParent(
                f"{task_identifier(project.key, parent_number)} does not exist in this project"
            )
        if parent.type not in allowed:
            raise InvalidTaskParent(
                f"The parent of {_with_article(task_type)} must be {_any_of(allowed)}"
            )
        return parent

    async def _check_assignee(self, project: Project, user_id: uuid.UUID | None) -> None:
        # Early check for a clear error; the composite FK to project_members is the real guarantee
        if user_id is None:
            return
        member = await self.projects.get_member(project.project_id, user_id, project.organization_id)
        if member is None:
            raise AssigneeNotInProject(user_id)

    async def _check_status(self, project: Project, status_id: uuid.UUID) -> str:
        """Name of the status, which must belong to the project's workflow."""
        status = await self.workflow.repository.get_status(project.project_id, status_id)
        if status is None:
            raise StatusNotInProject(status_id)
        return status.name

    async def create_task(self, project: Project, data: TaskCreate, actor_id: uuid.UUID) -> TaskRead:
        if data.bug is not None and data.type != TaskType.BUG:
            raise BugDetailsNotAllowed()
        if data.estimate_minutes is not None and data.type not in ESTIMATED_TYPES:
            raise EstimateNotAllowed()
        parent = await self._resolve_parent(project, data.type, data.parent_number)
        await self._check_assignee(project, data.assignee_id)
        # New items start in the initial status, unless another status of the
        # workflow is chosen (e.g. created from a board column)
        if data.status_id is None:
            status_id = (await self.workflow.get_initial_status(project)).status_id
        else:
            await self._check_status(project, data.status_id)
            status_id = data.status_id

        try:
            # Savepoint: a lost race must not invalidate the caller's transaction
            async with self.db.begin_nested():
                number = await self.repository.next_number(project.project_id)
                task = Task(
                    organization_id=project.organization_id,
                    project_id=project.project_id,
                    number=number,
                    type=data.type,
                    parent_id=parent.task_id if parent is not None else None,
                    title=data.title,
                    description=data.description,
                    status_id=status_id,
                    priority=data.priority,
                    due_date=data.due_date,
                    assignee_id=data.assignee_id,
                    estimate_minutes=data.estimate_minutes,
                    created_by=actor_id,
                    updated_by=actor_id,
                )
                await self.repository.add(task)
                await ActivityRecorder(self.db).created(task, actor_id)
                if data.type == TaskType.BUG:
                    bug = data.bug or BugDetailsInput()
                    await self.repository.add(
                        BugDetails(
                            task_id=task.task_id,
                            organization_id=project.organization_id,
                            **bug.model_dump(),
                        )
                    )
        except IntegrityError as exc:
            # Lost a race: the assignee left the project, or the parent or the status
            # were deleted meanwhile
            raise self._lost_race(data.assignee_id) from exc

        return await self.get_task(project, number)

    async def update_task(
        self, project: Project, number: int, data: TaskUpdate, actor_id: uuid.UUID
    ) -> TaskRead:
        task = await self.repository.get(project.project_id, number)
        if task is None:
            raise TaskNotFound(number)

        fields = data.model_dump(exclude_unset=True)
        bug_fields = fields.pop("bug", None)
        if bug_fields is not None and task.type != TaskType.BUG:
            raise BugDetailsNotAllowed()
        if fields.get("estimate_minutes") is not None and task.type not in ESTIMATED_TYPES:
            raise EstimateNotAllowed()
        if "parent_number" in fields:
            parent = await self._resolve_parent(project, task.type, fields.pop("parent_number"))
            fields["parent_id"] = parent.task_id if parent is not None else None
        if fields.get("assignee_id") is not None:
            await self._check_assignee(project, fields["assignee_id"])
        if "status_id" in fields and fields["status_id"] != task.status_id:
            to_name = await self._check_status(project, fields["status_id"])
            if not await self.workflow.is_transition_allowed(
                project, task.status_id, fields["status_id"]
            ):
                from_name = await self._check_status(project, task.status_id)
                raise TransitionNotAllowed(from_name, to_name)

        # Only values that actually differ: a no-op PATCH must not touch updated_by/updated_at
        changes = {field: value for field, value in fields.items() if getattr(task, field) != value}
        bug = await self.repository.get_bug_details(task.task_id) if bug_fields else None
        bug_changes = (
            {field: value for field, value in bug_fields.items() if getattr(bug, field) != value}
            if bug is not None and bug_fields
            else {}
        )
        if changes or bug_changes:
            try:
                async with self.db.begin_nested():
                    # History first: it reads the old values from the task
                    recorder = ActivityRecorder(self.db)
                    await recorder.task_changed(task, changes, actor_id)
                    if bug_changes:
                        await recorder.bug_changed(task, bug, bug_changes, actor_id)
                    for field, value in changes.items():
                        setattr(task, field, value)
                    for field, value in bug_changes.items():
                        setattr(bug, field, value)
                    task.updated_by = actor_id
                    # Editing the bug data is editing the bug: bump updated_at even if
                    # no column of the task itself changed
                    task.updated_at = func.now()
                    await self.db.flush()
            except IntegrityError as exc:
                raise self._lost_race(changes.get("assignee_id")) from exc
            await self.db.refresh(task)

        return await self.get_task(project, number)

    async def delete_task(self, project: Project, number: int, actor_id: uuid.UUID) -> None:
        """Deleting a task (or bug) also deletes its subtasks. Deleting an epic keeps
        its tasks (they are just moved out of the epic)."""
        task = await self.repository.get(project.project_id, number)
        if task is None:
            raise TaskNotFound(number)
        if task.type == TaskType.EPIC:
            # Its tasks stay, outside any epic: that change goes to their history
            children = await self.repository.list_children(task)
            await ActivityRecorder(self.db).tasks_changed(
                children, "parent_id", None, actor_id, TaskEventReason.EPIC_DELETED
            )
            await self.repository.unlink_children(task, actor_id)
        await self.repository.delete(task)

    @staticmethod
    def _lost_race(assignee_id: uuid.UUID | None) -> Exception:
        if assignee_id is not None:
            return AssigneeNotInProject(assignee_id)
        return InvalidTaskParent("The parent task or the status no longer exists")
