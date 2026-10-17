from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.core.dependencies import DBSession
from app.core.pagination import Page, Pagination
from app.modules.projects.dependencies import ProjectViewer
from app.modules.tasks.exceptions import TaskNotFound

from .schemas import ActivityFilter, ActivityItemRead
from .service import ActivityService

# Activity of the work items: comments and history together. Any project role.
router = APIRouter(prefix="/projects/{project_id}", tags=["Activity"])

TaskNumber = Annotated[int, Path(ge=1, description="Number of the task in the project (ATH-12 -> 12)")]


@router.get("/tasks/{number}/activity", response_model=Page[ActivityItemRead])
async def task_activity(
    number: TaskNumber,
    context: ProjectViewer,
    pagination: Pagination,
    db: DBSession,
    only: Annotated[
        ActivityFilter, Query(description="all, comments (only comments) or history")
    ] = ActivityFilter.ALL,
):
    """Comments and history of the work item, newest first, one page at a time."""
    try:
        items, total = await ActivityService(db).list_for_task(
            context.project, number, only, limit=pagination.limit, offset=pagination.offset
        )
    except TaskNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return Page.build(items, total, pagination)
