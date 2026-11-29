import datetime
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Project
from app.modules.tasks.exceptions import TaskNotFound
from app.modules.tasks.models import Task, TaskType
from app.modules.tasks.repository import TaskRepository
from app.modules.users.models import User

from .exceptions import InvalidTimeEntry, NotEntryAuthor, TimeEntryNotFound
from .models import TimeEntry
from .repository import TimeEntryRepository
from .schemas import (
    ReportEpicRead,
    ReportUserRead,
    ReportUserWeekRead,
    ReportWeekRead,
    TaskTimeRead,
    TimeEntryCreate,
    TimeEntryRead,
    TimeEntryTaskRead,
    TimeEntryUpdate,
    TimeEntryUserRead,
    TimeReportRead,
)


def _latest_today() -> datetime.date:
    """The latest "today" on Earth (UTC+14). A day before it is not in the future for
    anyone, whatever the user's time zone."""
    return (datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=14)).date()


def _check_not_future(work_date: datetime.date) -> None:
    if work_date > _latest_today():
        raise InvalidTimeEntry("Time cannot be logged in the future")


def _task_ref(project: Project, task: Task) -> TimeEntryTaskRead:
    return TimeEntryTaskRead(
        task_id=task.task_id,
        number=task.number,
        identifier=f"{project.key}-{task.number}",
        type=task.type,
        title=task.title,
    )


def _user_ref(user: User) -> TimeEntryUserRead:
    return TimeEntryUserRead(user_id=user.user_id, email=user.email, full_name=user.full_name)


def _entry_read(project: Project, entry: TimeEntry, task: Task, user: User) -> TimeEntryRead:
    return TimeEntryRead(
        time_entry_id=entry.time_entry_id,
        task=_task_ref(project, task),
        user=_user_ref(user),
        work_date=entry.work_date,
        minutes=entry.minutes,
        comment=entry.comment,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


class TimeEntryService:
    """Time logged on the tasks of one project. The caller has already checked access
    to the project (``ProjectContext``). Only flushes: the caller commits."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = TimeEntryRepository(db)
        self.tasks = TaskRepository(db)

    async def _get_task(self, project: Project, number: int) -> Task:
        task = await self.tasks.get(project.project_id, number)
        if task is None:
            raise TaskNotFound(number)
        return task

    async def list_for_task(self, project: Project, number: int) -> TaskTimeRead:
        task = await self._get_task(project, number)
        rows = await self.repository.list_for_task(project.project_id, task.task_id)
        entries = [_entry_read(project, *row) for row in rows]
        return TaskTimeRead(entries=entries, total_minutes=sum(e.minutes for e in entries))

    async def create(
        self, project: Project, number: int, data: TimeEntryCreate, user_id: uuid.UUID
    ) -> TimeEntryRead:
        """Logs time of ``user_id`` (the current user) on a task, bug or subtask."""
        task = await self._get_task(project, number)
        if task.type == TaskType.EPIC:
            raise InvalidTimeEntry("Time is logged on the tasks and bugs of an epic, not on the epic")
        _check_not_future(data.work_date)

        entry = TimeEntry(
            organization_id=project.organization_id,
            project_id=project.project_id,
            task_id=task.task_id,
            task_type=task.type,
            user_id=user_id,
            work_date=data.work_date,
            minutes=data.minutes,
            comment=data.comment,
            created_by=user_id,
        )
        try:
            async with self.db.begin_nested():
                await self.repository.add(entry)
        except IntegrityError as exc:
            # The task was deleted meanwhile
            raise TaskNotFound(number) from exc
        return await self._read(project, entry.time_entry_id)

    async def _read(self, project: Project, time_entry_id: uuid.UUID) -> TimeEntryRead:
        row = await self.repository.get_row(time_entry_id)
        assert row is not None
        return _entry_read(project, *row)

    async def _get_own(
        self, project: Project, time_entry_id: uuid.UUID, user_id: uuid.UUID, *, is_admin: bool
    ) -> TimeEntry:
        entry = await self.repository.get(project.project_id, time_entry_id)
        if entry is None:
            raise TimeEntryNotFound(time_entry_id)
        if entry.user_id != user_id and not is_admin:
            raise NotEntryAuthor()
        return entry

    async def update(
        self,
        project: Project,
        time_entry_id: uuid.UUID,
        data: TimeEntryUpdate,
        user_id: uuid.UUID,
        *,
        is_admin: bool,
    ) -> TimeEntryRead:
        """Only its author, or an admin of the project, changes an entry."""
        entry = await self._get_own(project, time_entry_id, user_id, is_admin=is_admin)
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(entry, field) != value
        }
        if "work_date" in changes:
            _check_not_future(changes["work_date"])
        if changes:
            for field, value in changes.items():
                setattr(entry, field, value)
            await self.db.flush()
            await self.db.refresh(entry)
        return await self._read(project, entry.time_entry_id)

    async def delete(
        self, project: Project, time_entry_id: uuid.UUID, user_id: uuid.UUID, *, is_admin: bool
    ) -> None:
        entry = await self._get_own(project, time_entry_id, user_id, is_admin=is_admin)
        await self.repository.delete(entry)

    # Report

    async def report(
        self, project: Project, date_from: datetime.date | None, date_to: datetime.date | None
    ) -> TimeReportRead:
        pid = project.project_id
        total, count, first_day, last_day = await self.repository.totals(pid, date_from, date_to)

        logged = dict((await self.repository.logged_by_epic(pid, date_from, date_to)))
        estimates = dict((await self.repository.estimates_by_epic(pid)))
        by_epic = [
            ReportEpicRead(
                epic=_task_ref(project, epic),
                estimate_minutes=estimates.get(epic.task_id, 0),
                logged_minutes=logged.get(epic.task_id, 0),
            )
            for epic in await self.repository.epics(pid)
        ]
        if logged.get(None) or estimates.get(None):
            by_epic.append(
                ReportEpicRead(
                    epic=None,
                    estimate_minutes=estimates.get(None, 0),
                    logged_minutes=logged.get(None, 0),
                )
            )

        by_user = [
            ReportUserRead(user=_user_ref(user), minutes=minutes)
            for user, minutes in await self.repository.logged_by_user(pid, date_from, date_to)
        ]

        by_user_week = [
            ReportUserWeekRead(user=_user_ref(user), week_start=week, minutes=minutes)
            for user, week, minutes in await self.repository.logged_by_user_week(pid, date_from, date_to)
        ]

        weeks = dict(await self.repository.logged_by_week(pid, date_from, date_to))
        # A closed period (validated by the router) is shown whole; otherwise from the
        # first to the last week with entries
        bounded = date_from is not None and date_to is not None
        start = date_from if bounded else first_day
        end = date_to if bounded else last_day
        by_week: list[ReportWeekRead] = []
        if start is not None and end is not None:
            week = start - datetime.timedelta(days=start.weekday())
            while week <= end:
                by_week.append(ReportWeekRead(week_start=week, minutes=weeks.get(week, 0)))
                week += datetime.timedelta(weeks=1)

        return TimeReportRead(
            date_from=date_from,
            date_to=date_to,
            total_minutes=total,
            entry_count=count,
            estimate_minutes=sum(estimates.values()),
            logged_on_estimated_minutes=await self.repository.logged_on_estimated(
                pid, date_from, date_to
            ),
            by_epic=by_epic,
            by_user=by_user,
            by_week=by_week,
            by_user_week=by_user_week,
        )
