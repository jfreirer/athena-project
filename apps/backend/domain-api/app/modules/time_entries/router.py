import datetime
import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.core.dependencies import DBSession
from app.modules.projects.dependencies import ProjectContributor, ProjectViewer
from app.modules.projects.models import ProjectRole
from app.modules.tasks.exceptions import TaskNotFound

from .exceptions import InvalidTimeEntry, NotEntryAuthor, TimeEntryNotFound
from .schemas import TaskTimeRead, TimeEntryCreate, TimeEntryRead, TimeEntryUpdate, TimeReportRead
from .service import TimeEntryService

# Time logged on the tasks of a project.
# Reading: any project role. Logging: project member or admin, always as themselves.
# Changing or deleting an entry: its author, or a project admin (or organization admin).
router = APIRouter(prefix="/projects/{project_id}", tags=["Time"])

TaskNumber = Annotated[int, Path(ge=1, description="Number of the task in the project (ATH-12 -> 12)")]

# Longest closed period of the report (its weeks are listed one by one)
MAX_REPORT_DAYS = 366 * 5


def _task_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")


def _entry_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Time entry not found")


def _invalid(exc: InvalidTimeEntry) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=exc.reason)


def _not_author() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only its author or a project admin can change this entry",
    )


@router.get("/tasks/{number}/time", response_model=TaskTimeRead)
async def list_task_time(number: TaskNumber, context: ProjectViewer, db: DBSession):
    """Entries of the task and of everything below it, newest first, with their total."""
    try:
        return await TimeEntryService(db).list_for_task(context.project, number)
    except TaskNotFound:
        raise _task_not_found()


@router.post(
    "/tasks/{number}/time", response_model=TimeEntryRead, status_code=status.HTTP_201_CREATED
)
async def log_time(number: TaskNumber, data: TimeEntryCreate, context: ProjectContributor, db: DBSession):
    """Logs time of the current user on a task, bug or subtask (not on an epic, not in
    the future, 1 minute to 24 hours)."""
    try:
        entry = await TimeEntryService(db).create(
            context.project, number, data, context.tenant.user.user_id
        )
    except TaskNotFound:
        raise _task_not_found()
    except InvalidTimeEntry as exc:
        raise _invalid(exc)
    await db.commit()
    return entry


@router.patch("/time/{time_entry_id}", response_model=TimeEntryRead)
async def update_time_entry(
    time_entry_id: uuid.UUID, data: TimeEntryUpdate, context: ProjectContributor, db: DBSession
):
    try:
        entry = await TimeEntryService(db).update(
            context.project,
            time_entry_id,
            data,
            context.tenant.user.user_id,
            is_admin=context.has_role(ProjectRole.ADMIN),
        )
    except TimeEntryNotFound:
        raise _entry_not_found()
    except NotEntryAuthor:
        raise _not_author()
    except InvalidTimeEntry as exc:
        raise _invalid(exc)
    await db.commit()
    return entry


@router.delete("/time/{time_entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_time_entry(
    time_entry_id: uuid.UUID, context: ProjectContributor, db: DBSession
) -> None:
    try:
        await TimeEntryService(db).delete(
            context.project,
            time_entry_id,
            context.tenant.user.user_id,
            is_admin=context.has_role(ProjectRole.ADMIN),
        )
    except TimeEntryNotFound:
        raise _entry_not_found()
    except NotEntryAuthor:
        raise _not_author()
    await db.commit()


@router.get("/time/report", response_model=TimeReportRead)
async def time_report(
    context: ProjectViewer,
    db: DBSession,
    date_from: Annotated[datetime.date | None, Query(alias="from", description="First day (included)")] = None,
    date_to: Annotated[datetime.date | None, Query(alias="to", description="Last day (included)")] = None,
):
    """Time logged on the project in the period: total, by epic (with estimates), by
    person and by week."""
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The period starts after it ends",
            )
        if (date_to - date_from).days > MAX_REPORT_DAYS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="The period cannot be longer than 5 years",
            )
    return await TimeEntryService(db).report(context.project, date_from, date_to)
