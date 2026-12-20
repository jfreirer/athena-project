"""Analysis of a project in a period: the flow of its tasks, how their estimates compare with
the time they took, and the state of the backlog. Tasks and bugs only: epics are not
estimated and subtasks are counted in their task."""

import datetime

from sqlalchemy import Date, and_, cast, distinct, func, or_, select
from sqlalchemy import case as case_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.models import TaskEvent, TaskEventKind
from app.modules.projects.models import Project
from app.modules.tasks.models import Task, TaskType
from app.modules.time_entries.repository import logged_minutes_of
from app.modules.workflows.statuses import STATUSES, StatusCategory, category_of

from .schemas import (
    AnalysisRead,
    BacklogRead,
    EstimatePointRead,
    EstimatesRead,
    FlowRead,
    FlowWeekRead,
    StatusCountRead,
)

COUNTED_TYPES = [TaskType.TASK, TaskType.BUG]


def _bounds(date_from: datetime.date | None, date_to: datetime.date | None):
    """The period as instants (UTC): from the start of its first day to the start of the day
    after its last one."""
    start = (
        datetime.datetime.combine(date_from, datetime.time.min, tzinfo=datetime.UTC)
        if date_from
        else None
    )
    end = (
        datetime.datetime.combine(
            date_to + datetime.timedelta(days=1), datetime.time.min, tzinfo=datetime.UTC
        )
        if date_to
        else None
    )
    return start, end


def _between(column, start, end) -> list:
    conditions = []
    if start is not None:
        conditions.append(column >= start)
    if end is not None:
        conditions.append(column < end)
    return conditions


def _weeks(
    date_from: datetime.date | None, date_to: datetime.date | None, found: set[datetime.date]
) -> list[datetime.date]:
    """Every Monday of the period; open periods go from the first week with data to the last."""
    if date_from is not None and date_to is not None:
        first, last = date_from, date_to
    elif found:
        first, last = min(found), max(found)
    else:
        return []
    week = first - datetime.timedelta(days=first.weekday())
    weeks = []
    while week <= last:
        weeks.append(week)
        week += datetime.timedelta(weeks=1)
    return weeks


async def flow(
    db: AsyncSession, project: Project, date_from: datetime.date | None, date_to: datetime.date | None
) -> FlowRead:
    start, end = _bounds(date_from, date_to)
    week = cast(func.date_trunc("week", TaskEvent.created_at), Date)

    created = dict(
        (
            await db.execute(
                select(week, func.count())
                .select_from(TaskEvent)
                .join(Task, Task.task_id == TaskEvent.task_id)
                .where(
                    TaskEvent.project_id == project.project_id,
                    TaskEvent.kind == TaskEventKind.CREATED,
                    Task.type.in_(COUNTED_TYPES),
                    *_between(TaskEvent.created_at, start, end),
                )
                .group_by(week)
            )
        ).all()
    )
    completed = dict(
        (
            await db.execute(
                select(week, func.count(distinct(TaskEvent.task_id)))
                .select_from(TaskEvent)
                .join(Task, Task.task_id == TaskEvent.task_id)
                .where(
                    TaskEvent.project_id == project.project_id,
                    TaskEvent.kind == TaskEventKind.FIELD_CHANGED,
                    TaskEvent.data["field"].astext == "status",
                    TaskEvent.data["to"]["category"].astext == StatusCategory.DONE.value,
                    Task.type.in_(COUNTED_TYPES),
                    *_between(TaskEvent.created_at, start, end),
                )
                .group_by(week)
            )
        ).all()
    )

    weeks = _weeks(date_from, date_to, set(created) | set(completed))
    return FlowRead(
        by_week=[
            FlowWeekRead(
                week_start=day, created=created.get(day, 0), completed=completed.get(day, 0)
            )
            for day in weeks
        ],
        created_total=sum(created.values()),
        completed_total=sum(completed.values()),
    )


async def estimates(
    db: AsyncSession, project: Project, date_from: datetime.date | None, date_to: datetime.date | None
) -> EstimatesRead:
    """Finished tasks and bugs with an estimate, by the day they were finished."""
    start, end = _bounds(date_from, date_to)
    finished_at = (
        select(
            TaskEvent.task_id.label("task_id"),
            func.max(TaskEvent.created_at).label("finished_at"),
        )
        .where(
            TaskEvent.project_id == project.project_id,
            TaskEvent.kind == TaskEventKind.FIELD_CHANGED,
            TaskEvent.data["field"].astext == "status",
            TaskEvent.data["to"]["category"].astext == StatusCategory.DONE.value,
        )
        .group_by(TaskEvent.task_id)
        .subquery()
    )
    rows = (
        await db.execute(
            select(
                Task.number,
                Task.title,
                Task.estimate_minutes,
                logged_minutes_of(Task.task_id).label("actual_minutes"),
            )
            .join(finished_at, finished_at.c.task_id == Task.task_id)
            .where(
                Task.project_id == project.project_id,
                Task.type.in_(COUNTED_TYPES),
                Task.estimate_minutes.is_not(None),
                category_of(Task.status_id) == StatusCategory.DONE,
                *_between(finished_at.c.finished_at, start, end),
            )
            .order_by(Task.number)
        )
    ).all()
    return EstimatesRead(
        points=[
            EstimatePointRead(
                key=f"{project.key}-{row.number}",
                title=row.title,
                estimate_minutes=row.estimate_minutes,
                actual_minutes=row.actual_minutes,
            )
            for row in rows
        ]
    )


async def backlog(
    db: AsyncSession,
    project: Project,
    date_from: datetime.date | None,
    date_to: datetime.date | None,
    today: datetime.date,
) -> BacklogRead:
    """Tasks and bugs created in the period, by their status as it is now."""
    start, end = _bounds(date_from, date_to)
    scope = [
        Task.project_id == project.project_id,
        Task.type.in_(COUNTED_TYPES),
        *_between(Task.created_at, start, end),
    ]
    open_task = category_of(Task.status_id) != StatusCategory.DONE

    counts = dict(
        (
            await db.execute(
                select(Task.status_id, func.count()).where(*scope).group_by(Task.status_id)
            )
        ).all()
    )
    totals = (
        await db.execute(
            select(
                func.count(),
                func.count(case_((and_(open_task, Task.due_date < today), 1))),
                func.count(case_((and_(open_task, Task.estimate_minutes.is_(None)), 1))),
                func.count(
                    case_((or_(Task.description.is_(None), func.trim(Task.description) == ""), 1)),
                ),
            ).where(*scope)
        )
    ).one()

    return BacklogRead(
        by_status=[
            StatusCountRead(status=status.value, name=info.name, count=counts.get(status, 0))
            for status, info in STATUSES.items()
        ],
        total=totals[0],
        overdue=totals[1],
        without_estimate=totals[2],
        without_description=totals[3],
    )


async def project_analysis(
    db: AsyncSession, project: Project, date_from: datetime.date | None, date_to: datetime.date | None
) -> AnalysisRead:
    today = datetime.datetime.now(datetime.UTC).date()
    return AnalysisRead(
        date_from=date_from,
        date_to=date_to,
        flow=await flow(db, project, date_from, date_to),
        estimates=await estimates(db, project, date_from, date_to),
        backlog=await backlog(db, project, date_from, date_to, today),
    )
