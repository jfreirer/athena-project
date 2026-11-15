import datetime
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Row, Select, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.listing import Sorting, SortOrder, order_by
from app.modules.comments.models import Comment
from app.modules.projects.models import Project, ProjectMember
from app.modules.time_entries.repository import logged_minutes_of
from app.modules.users.models import User
from app.modules.workflows.models import StatusCategory, WorkflowStatus

from .models import BugDetails, BugSeverity, Task, TaskPriority, TaskType
from .schemas import TaskSort

Parent = aliased(Task, name="parent")
Child = aliased(Task, name="child")
Status = aliased(WorkflowStatus, name="status")
ParentStatus = aliased(WorkflowStatus, name="parent_status")
ChildStatus = aliased(WorkflowStatus, name="child_status")

# "12", "#12" or "ATH-12": a search for a task number
_NUMBER_SEARCH = re.compile(r"^(?:#|[A-Za-z][A-Za-z0-9]*-)?(\d{1,9})$")

DEFAULT_TASK_SORTING = Sorting(TaskSort.NUMBER, SortOrder.ASC)

_PRIORITY_RANK = case(
    {
        TaskPriority.LOW: 1,
        TaskPriority.MEDIUM: 2,
        TaskPriority.HIGH: 3,
        TaskPriority.URGENT: 4,
    },
    value=Task.priority,
)
_TYPE_RANK = case(
    {TaskType.EPIC: 1, TaskType.TASK: 2, TaskType.BUG: 3, TaskType.SUBTASK: 4},
    value=Task.type,
)


def _logged_minutes():
    """Minutes logged on the task and everything below it (correlated with ``Task``)."""
    return logged_minutes_of(Task.task_id)


def _total_estimate():
    """Estimate of the task or bug; for an epic, the sum of its children's estimates."""
    children_estimate = (
        select(func.sum(Child.estimate_minutes)).where(Child.parent_id == Task.task_id)
    ).scalar_subquery()
    return case((Task.type == TaskType.EPIC, children_estimate), else_=Task.estimate_minutes)


def _sort_columns(sort: TaskSort):
    """ORDER BY expression of each sort field (uses the joins of ``TaskRepository._rows``)."""
    return {
        TaskSort.NUMBER: Task.number,
        TaskSort.TITLE: func.lower(Task.title),
        TaskSort.TYPE: _TYPE_RANK,
        TaskSort.STATUS: Status.position,
        TaskSort.PRIORITY: _PRIORITY_RANK,
        TaskSort.ASSIGNEE: func.lower(func.coalesce(User.full_name, User.email)),
        TaskSort.DUE_DATE: Task.due_date,
        TaskSort.LOGGED: _logged_minutes(),
        TaskSort.ESTIMATE: _total_estimate(),
    }[sort]


# A task with its parent, its assignee and the number of children (total, done)
TaskRow = Row[
    tuple[
        Task,
        WorkflowStatus,
        Task | None,
        WorkflowStatus | None,
        User | None,
        BugDetails | None,
        int,
        int,
        int,
        int | None,
        int,
    ]
]


@dataclass(frozen=True, slots=True)
class TaskFilters:
    """Every filter is optional; lists match any of their values."""

    types: Sequence[TaskType] = ()
    status_ids: Sequence[uuid.UUID] = ()
    status_categories: Sequence[StatusCategory] = ()
    # Only bugs of these severities
    severities: Sequence[BugSeverity] = ()
    assignee_id: uuid.UUID | None = None
    # Only tasks without assignee (ignored if assignee_id is set)
    unassigned: bool = False
    # Children of this task/epic (by number)
    parent_number: int | None = None
    # Only items without parent, e.g. tasks outside any epic (ignored if parent_number is set)
    without_parent: bool = False
    # Title contains it (case-insensitive), or it is the task number
    search: str | None = None


@dataclass(frozen=True, slots=True)
class AssignedFilters:
    """Filters of the tasks assigned to a user, across projects."""

    status_categories: Sequence[StatusCategory] = ()
    # Due date between these days (both included)
    due_from: datetime.date | None = None
    due_to: datetime.date | None = None


class TaskRepository:
    """Data access for the tasks of a project.

    Every query filters by project_id; the caller guarantees the project belongs to
    the active organization (``ProjectContext``). Never commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def next_number(self, project_id: uuid.UUID) -> int:
        """Hands out the next task number of the project.

        The UPDATE locks the project row until the transaction ends, so concurrent
        creations are serialized and never get the same number.
        """
        result = await self.db.execute(
            update(Project)
            .where(Project.project_id == project_id)
            # Keep updated_at: handing out a number does not modify the project
            .values(task_counter=Project.task_counter + 1, updated_at=Project.updated_at)
            .returning(Project.task_counter)
        )
        return result.scalar_one()

    @staticmethod
    def _filters(project_id: uuid.UUID, filters: TaskFilters) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = [Task.project_id == project_id]
        if filters.types:
            conditions.append(Task.type.in_(filters.types))
        if filters.status_ids:
            conditions.append(Task.status_id.in_(filters.status_ids))
        if filters.status_categories:
            conditions.append(Status.category.in_(filters.status_categories))
        if filters.severities:
            conditions.append(BugDetails.severity.in_(filters.severities))
        if filters.assignee_id is not None:
            conditions.append(Task.assignee_id == filters.assignee_id)
        elif filters.unassigned:
            conditions.append(Task.assignee_id.is_(None))
        if filters.parent_number is not None:
            conditions.append(Parent.number == filters.parent_number)
        elif filters.without_parent:
            conditions.append(Task.parent_id.is_(None))
        if filters.search:
            # Escape LIKE wildcards: the term is matched literally
            escaped = (
                filters.search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            )
            matches = [Task.title.ilike(f"%{escaped}%", escape="\\")]
            number = _NUMBER_SEARCH.match(filters.search)
            if number:
                matches.append(Task.number == int(number.group(1)))
            conditions.append(or_(*matches))
        return conditions

    @staticmethod
    def _joins[T: Select](query: T) -> T:
        """The tables the filters may use: status, parent and bug details."""
        return (
            query.join(Status, Status.status_id == Task.status_id)
            .outerjoin(Parent, Parent.task_id == Task.parent_id)
            .outerjoin(BugDetails, BugDetails.task_id == Task.task_id)
        )

    @classmethod
    def _rows(cls) -> Select:
        children = select(func.count()).where(Child.parent_id == Task.task_id)
        done_children = (
            select(func.count())
            .select_from(Child)
            .join(ChildStatus, ChildStatus.status_id == Child.status_id)
            .where(Child.parent_id == Task.task_id, ChildStatus.category == StatusCategory.DONE)
        )
        return cls._joins(
            select(
                Task,
                Status,
                Parent,
                ParentStatus,
                User,
                BugDetails,
                children.scalar_subquery(),
                done_children.scalar_subquery(),
                _logged_minutes(),
                _total_estimate(),
                select(func.count()).where(Comment.task_id == Task.task_id).scalar_subquery(),
            )
        ).outerjoin(ParentStatus, ParentStatus.status_id == Parent.status_id).outerjoin(
            User, User.user_id == Task.assignee_id
        )

    async def list(
        self,
        project_id: uuid.UUID,
        filters: TaskFilters,
        *,
        limit: int,
        offset: int,
        sorting: Sorting[TaskSort] = DEFAULT_TASK_SORTING,
    ) -> Sequence[TaskRow]:
        """One page of tasks, by number (creation order) unless ``sorting`` says otherwise."""
        result = await self.db.execute(
            self._rows()
            .where(*self._filters(project_id, filters))
            # number breaks ties so pages are stable
            .order_by(*order_by(_sort_columns(sorting.sort), sorting.order, Task.number))
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count(self, project_id: uuid.UUID, filters: TaskFilters) -> int:
        result = await self.db.execute(
            self._joins(select(func.count()).select_from(Task)).where(
                *self._filters(project_id, filters)
            )
        )
        return result.scalar_one()

    @staticmethod
    def _assigned_conditions(
        organization_id: uuid.UUID, user_id: uuid.UUID, filters: AssignedFilters
    ) -> list[ColumnElement[bool]]:
        conditions: list[ColumnElement[bool]] = [
            Task.organization_id == organization_id,
            Task.assignee_id == user_id,
        ]
        if filters.status_categories:
            conditions.append(Status.category.in_(filters.status_categories))
        if filters.due_from is not None:
            conditions.append(Task.due_date >= filters.due_from)
        if filters.due_to is not None:
            conditions.append(Task.due_date <= filters.due_to)
        return conditions

    async def list_assigned_rows(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        filters: AssignedFilters,
        *,
        limit: int,
        offset: int,
    ) -> Sequence[Row]:
        """One page of the tasks assigned to ``user_id`` in any project of the organization.

        Each row is a ``TaskRow`` followed by its ``Project`` and the role of the user in it.
        Closest due date first (without one, last), then the most urgent.
        """
        result = await self.db.execute(
            self._rows()
            .add_columns(Project, ProjectMember.role)
            .join(Project, Project.project_id == Task.project_id)
            .join(
                ProjectMember,
                (ProjectMember.project_id == Task.project_id)
                & (ProjectMember.user_id == user_id),
            )
            .where(*self._assigned_conditions(organization_id, user_id, filters))
            .order_by(
                Task.due_date.asc().nulls_last(),
                _PRIORITY_RANK.desc(),
                Project.key,
                Task.number,
            )
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count_assigned(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, filters: AssignedFilters
    ) -> int:
        result = await self.db.execute(
            self._joins(select(func.count()).select_from(Task)).where(
                *self._assigned_conditions(organization_id, user_id, filters)
            )
        )
        return result.scalar_one()

    async def get_row(self, project_id: uuid.UUID, number: int) -> TaskRow | None:
        result = await self.db.execute(
            self._rows().where(Task.project_id == project_id, Task.number == number)
        )
        return result.one_or_none()

    async def get(self, project_id: uuid.UUID, number: int) -> Task | None:
        result = await self.db.execute(
            select(Task).where(Task.project_id == project_id, Task.number == number)
        )
        return result.scalar_one_or_none()

    async def add(self, *rows: Task | BugDetails) -> None:
        self.db.add_all(rows)
        await self.db.flush()

    async def get_bug_details(self, task_id: uuid.UUID) -> BugDetails | None:
        return await self.db.get(BugDetails, task_id)

    async def list_children(self, task: Task) -> Sequence[Task]:
        result = await self.db.execute(
            select(Task).where(Task.project_id == task.project_id, Task.parent_id == task.task_id)
        )
        return result.scalars().all()

    async def list_assigned(
        self, organization_id: uuid.UUID, user_id: uuid.UUID, project_id: uuid.UUID | None = None
    ) -> Sequence[Task]:
        """Tasks assigned to ``user_id`` in the organization (or only in ``project_id``)."""
        conditions = [Task.organization_id == organization_id, Task.assignee_id == user_id]
        if project_id is not None:
            conditions.append(Task.project_id == project_id)
        result = await self.db.execute(select(Task).where(*conditions))
        return result.scalars().all()

    async def list_in_status(self, project_id: uuid.UUID, status_id: uuid.UUID) -> Sequence[Task]:
        result = await self.db.execute(
            select(Task).where(Task.project_id == project_id, Task.status_id == status_id)
        )
        return result.scalars().all()

    async def unlink_children(self, task: Task, actor_id: uuid.UUID) -> None:
        """Moves the children of ``task`` out of it (used for the tasks of an epic)."""
        await self.db.execute(
            update(Task)
            .where(Task.project_id == task.project_id, Task.parent_id == task.task_id)
            .values(parent_id=None, updated_by=actor_id)
        )

    async def delete(self, task: Task) -> None:
        # Its children (subtasks) are removed by the database (ON DELETE CASCADE)
        await self.db.delete(task)
        await self.db.flush()
