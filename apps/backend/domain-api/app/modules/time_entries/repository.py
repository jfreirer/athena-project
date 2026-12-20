import datetime
import uuid
from collections.abc import Sequence

from sqlalchemy import Date, Row, case, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.tasks.models import Task, TaskType
from app.modules.users.models import User

from .models import TimeEntry

# The task an entry was logged on, and its parent (for subtasks: the task or bug)
EntryTask = aliased(Task, name="entry_task")
EntryParent = aliased(Task, name="entry_parent")


def descendant_or_self(task_id) -> object:
    """Condition on ``EntryTask``/``EntryParent``: the entry is on ``task_id`` or below it
    (its subtasks; for an epic, its tasks and bugs and their subtasks)."""
    return or_(
        EntryTask.task_id == task_id,
        EntryTask.parent_id == task_id,
        EntryParent.parent_id == task_id,
    )


def _entries_with_tasks(*columns):
    """``columns`` of the entries joined with their task (and its parent)."""
    return (
        select(*columns)
        .select_from(TimeEntry)
        .join(EntryTask, EntryTask.task_id == TimeEntry.task_id)
        .outerjoin(EntryParent, EntryParent.task_id == EntryTask.parent_id)
    )


def logged_minutes_of(task_id) -> object:
    """Scalar subquery: minutes logged on ``task_id`` and everything below it. Correlates
    with the enclosing query when ``task_id`` is one of its columns."""
    return (
        _entries_with_tasks(func.coalesce(func.sum(TimeEntry.minutes), 0))
        .where(descendant_or_self(task_id))
        .scalar_subquery()
    )


# The epic an entry counts for: the parent of its task or bug (for a subtask, the
# parent of its parent). NULL: outside any epic
_entry_epic_id = case(
    (EntryTask.type == TaskType.SUBTASK, EntryParent.parent_id), else_=EntryTask.parent_id
)
# The task or bug an entry counts for (for a subtask, its parent)
_entry_root_id = case(
    (EntryTask.type == TaskType.SUBTASK, EntryParent.task_id), else_=EntryTask.task_id
)


class TimeEntryRepository:
    """Data access for the time entries of a project. Never commits."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_for_task(
        self, project_id: uuid.UUID, task_id: uuid.UUID
    ) -> Sequence[Row[tuple[TimeEntry, Task, User]]]:
        """Entries on the task and below it, newest first."""
        result = await self.db.execute(
            _entries_with_tasks(TimeEntry, EntryTask, User)
            .join(User, User.user_id == TimeEntry.user_id)
            .where(TimeEntry.project_id == project_id, descendant_or_self(task_id))
            .order_by(
                TimeEntry.work_date.desc(),
                TimeEntry.created_at.desc(),
                TimeEntry.time_entry_id,
            )
        )
        return result.all()

    async def get(self, project_id: uuid.UUID, time_entry_id: uuid.UUID) -> TimeEntry | None:
        result = await self.db.execute(
            select(TimeEntry).where(
                TimeEntry.project_id == project_id, TimeEntry.time_entry_id == time_entry_id
            )
        )
        return result.scalar_one_or_none()

    async def get_row(
        self, time_entry_id: uuid.UUID
    ) -> Row[tuple[TimeEntry, Task, User]] | None:
        result = await self.db.execute(
            select(TimeEntry, EntryTask, User)
            .join(EntryTask, EntryTask.task_id == TimeEntry.task_id)
            .join(User, User.user_id == TimeEntry.user_id)
            .where(TimeEntry.time_entry_id == time_entry_id)
        )
        return result.one_or_none()

    async def add(self, entry: TimeEntry) -> None:
        self.db.add(entry)
        await self.db.flush()

    async def delete(self, entry: TimeEntry) -> None:
        await self.db.delete(entry)
        await self.db.flush()

    # Report

    @staticmethod
    def _period(project_id: uuid.UUID, date_from: datetime.date | None, date_to: datetime.date | None):
        conditions = [TimeEntry.project_id == project_id]
        if date_from is not None:
            conditions.append(TimeEntry.work_date >= date_from)
        if date_to is not None:
            conditions.append(TimeEntry.work_date <= date_to)
        return conditions

    async def totals(self, project_id, date_from, date_to) -> Row[tuple[int, int, datetime.date | None, datetime.date | None]]:
        """Minutes, number of entries, and first and last day with entries in the period."""
        result = await self.db.execute(
            select(
                func.coalesce(func.sum(TimeEntry.minutes), 0),
                func.count(),
                func.min(TimeEntry.work_date),
                func.max(TimeEntry.work_date),
            ).where(*self._period(project_id, date_from, date_to))
        )
        return result.one()

    async def logged_by_epic(self, project_id, date_from, date_to) -> Sequence[Row[tuple[uuid.UUID | None, int]]]:
        result = await self.db.execute(
            _entries_with_tasks(_entry_epic_id, func.sum(TimeEntry.minutes))
            .where(*self._period(project_id, date_from, date_to))
            .group_by(_entry_epic_id)
        )
        return result.all()

    async def logged_on_estimated(self, project_id, date_from, date_to) -> int:
        """Minutes logged in the period on tasks and bugs that have an estimate (or on
        their subtasks)."""
        Root = aliased(Task, name="root")
        result = await self.db.execute(
            _entries_with_tasks(func.coalesce(func.sum(TimeEntry.minutes), 0))
            .join(Root, Root.task_id == _entry_root_id)
            .where(*self._period(project_id, date_from, date_to), Root.estimate_minutes.is_not(None))
        )
        return result.scalar_one()

    async def estimates_by_epic(self, project_id: uuid.UUID) -> Sequence[Row[tuple[uuid.UUID | None, int]]]:
        """Sum of the estimates of the tasks and bugs of each epic (None: outside any epic)."""
        result = await self.db.execute(
            select(Task.parent_id, func.sum(Task.estimate_minutes))
            .where(
                Task.project_id == project_id,
                Task.type.in_([TaskType.TASK, TaskType.BUG]),
                Task.estimate_minutes.is_not(None),
            )
            .group_by(Task.parent_id)
        )
        return result.all()

    async def epics(self, project_id: uuid.UUID) -> Sequence[Task]:
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id, Task.type == TaskType.EPIC)
            .order_by(Task.number)
        )
        return result.scalars().all()

    async def logged_by_user(self, project_id, date_from, date_to) -> Sequence[Row[tuple[User, int]]]:
        minutes = func.sum(TimeEntry.minutes)
        result = await self.db.execute(
            select(User, minutes)
            .join(TimeEntry, TimeEntry.user_id == User.user_id)
            .where(*self._period(project_id, date_from, date_to))
            .group_by(User.user_id)
            .order_by(minutes.desc(), User.email)
        )
        return result.all()

    async def logged_by_user_week(self, project_id, date_from, date_to) -> Sequence[Row[tuple[User, datetime.date, int]]]:
        # ISO weeks: date_trunc('week') is the Monday
        week = cast(func.date_trunc("week", TimeEntry.work_date), Date)
        minutes = func.sum(TimeEntry.minutes)
        result = await self.db.execute(
            select(User, week, minutes)
            .join(TimeEntry, TimeEntry.user_id == User.user_id)
            .where(*self._period(project_id, date_from, date_to))
            .group_by(User.user_id, week)
            .order_by(week, User.email)
        )
        return result.all()

    async def logged_by_week(self, project_id, date_from, date_to) -> Sequence[Row[tuple[datetime.date, int]]]:
        # ISO weeks: date_trunc('week') is the Monday
        week = cast(func.date_trunc("week", TimeEntry.work_date), Date)
        result = await self.db.execute(
            select(week, func.sum(TimeEntry.minutes))
            .where(*self._period(project_id, date_from, date_to))
            .group_by(week)
            .order_by(week)
        )
        return result.all()
