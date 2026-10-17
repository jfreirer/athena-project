import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.core.dependencies import DBSession
from app.core.listing import Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.projects.dependencies import ProjectAdmin, ProjectContributor, ProjectViewer

from app.modules.workflows.models import StatusCategory

from .exceptions import (
    AssigneeNotInProject,
    BugDetailsNotAllowed,
    EstimateNotAllowed,
    InvalidTaskParent,
    StatusNotInProject,
    TaskNotFound,
    TransitionNotAllowed,
)
from .models import BugSeverity, TaskType
from .repository import TaskFilters
from .schemas import TaskCreate, TaskRead, TaskSort, TaskUpdate
from .service import TaskService

# Epics, tasks, bugs and subtasks of a project, addressed by their number (ATH-12 -> 12).
# Reading: any role in the project. Creating and editing: project member or admin.
# Deleting: project admin. Organization admins can do everything.
router = APIRouter(
    prefix="/projects/{project_id}/tasks",
    tags=["Tasks"],
)

TaskNumber = Annotated[int, Path(ge=1, description="Number of the task in the project (ATH-12 -> 12)")]


def _task_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")


TaskInputError = (
    InvalidTaskParent,
    AssigneeNotInProject,
    StatusNotInProject,
    BugDetailsNotAllowed,
    EstimateNotAllowed,
    TransitionNotAllowed,
)


def _input_error(exc: Exception) -> HTTPException:
    if isinstance(exc, TransitionNotAllowed):
        # Valid data, but not from the current status
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, InvalidTaskParent):
        detail = exc.reason
    elif isinstance(exc, AssigneeNotInProject):
        detail = "The assignee must be a member of the project"
    elif isinstance(exc, StatusNotInProject):
        detail = "The status does not exist in this project"
    elif isinstance(exc, EstimateNotAllowed):
        detail = "Only tasks and bugs have an estimate"
    else:
        detail = "Only bugs have bug details"
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


@router.get("", response_model=Page[TaskRead])
async def list_tasks(
    context: ProjectViewer,
    pagination: Pagination,
    db: DBSession,
    sorting: Annotated[Sorting[TaskSort], Depends(sorting_params(TaskSort, TaskSort.NUMBER))],
    type: Annotated[list[TaskType] | None, Query(description="Any of these types")] = None,
    status_id: Annotated[
        list[uuid.UUID] | None, Query(description="Any of these workflow statuses")
    ] = None,
    status_category: Annotated[
        list[StatusCategory] | None,
        Query(description="Statuses of any of these categories (e.g. todo + in_progress)"),
    ] = None,
    severity: Annotated[
        list[BugSeverity] | None, Query(description="Bugs of any of these severities")
    ] = None,
    assignee_id: Annotated[uuid.UUID | None, Query()] = None,
    unassigned: Annotated[
        bool, Query(description="Only tasks without assignee (ignored with assignee_id)")
    ] = False,
    parent: Annotated[
        int | None, Query(ge=1, description="Children of this task or epic (its number)")
    ] = None,
    without_parent: Annotated[
        bool,
        Query(description="Only items without parent, e.g. tasks outside any epic (ignored with parent)"),
    ] = False,
    search: Annotated[
        str | None,
        Query(max_length=255, description="Title contains it, or task number (12, #12, ATH-12)"),
    ] = None,
):
    """Tasks of the project, one page at a time (by number unless ``sort`` says otherwise)."""
    filters = TaskFilters(
        types=type or (),
        status_ids=status_id or (),
        status_categories=status_category or (),
        severities=severity or (),
        assignee_id=assignee_id,
        unassigned=unassigned,
        parent_number=parent,
        without_parent=without_parent,
        search=search.strip() if search else None,
    )
    items, total = await TaskService(db).list_tasks(
        context.project,
        filters,
        limit=pagination.limit,
        offset=pagination.offset,
        sorting=sorting,
    )
    return Page.build(items, total, pagination)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(data: TaskCreate, context: ProjectContributor, db: DBSession):
    """Creates an epic, task, bug or subtask with the next number of the project, in
    the workflow's initial status unless ``status_id`` says otherwise."""
    try:
        task = await TaskService(db).create_task(
            context.project, data, actor_id=context.tenant.user.user_id
        )
    except TaskInputError as exc:
        raise _input_error(exc)
    await db.commit()
    return task


@router.get("/{number}", response_model=TaskRead)
async def get_task(number: TaskNumber, context: ProjectViewer, db: DBSession):
    try:
        return await TaskService(db).get_task(context.project, number)
    except TaskNotFound:
        raise _task_not_found()


@router.patch("/{number}", response_model=TaskRead)
async def update_task(
    number: TaskNumber, data: TaskUpdate, context: ProjectContributor, db: DBSession
):
    try:
        task = await TaskService(db).update_task(
            context.project, number, data, actor_id=context.tenant.user.user_id
        )
    except TaskNotFound:
        raise _task_not_found()
    except TaskInputError as exc:
        raise _input_error(exc)
    await db.commit()
    return task


@router.delete("/{number}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(number: TaskNumber, context: ProjectAdmin, db: DBSession) -> None:
    """Deletes the task and its subtasks. Deleting an epic keeps its tasks (outside any epic)."""
    try:
        await TaskService(db).delete_task(
            context.project, number, actor_id=context.tenant.user.user_id
        )
    except TaskNotFound:
        raise _task_not_found()
    await db.commit()
