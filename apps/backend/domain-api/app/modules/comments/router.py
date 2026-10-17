import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.core.dependencies import DBSession
from app.core.pagination import Page, Pagination
from app.modules.projects.dependencies import ProjectContributor, ProjectViewer
from app.modules.projects.models import ProjectRole
from app.modules.tasks.exceptions import TaskNotFound

from .exceptions import CommentNotFound, NotCommentAuthor
from .schemas import CommentCreate, CommentRead, CommentUpdate
from .service import CommentService

# Comments on a project and on its work items (plain text, no replies).
# Reading: any project role. Commenting: project member or admin (not viewers).
# Editing: the author. Deleting: the author or a project admin (or organization admin).
# The comments of a work item are read with its activity (GET .../tasks/{n}/activity).
router = APIRouter(prefix="/projects/{project_id}", tags=["Comments"])

TaskNumber = Annotated[int, Path(ge=1, description="Number of the task in the project (ATH-12 -> 12)")]


def _comment_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")


@router.get("/comments", response_model=Page[CommentRead])
async def list_project_comments(context: ProjectViewer, pagination: Pagination, db: DBSession):
    """Comments on the project itself, newest first."""
    items, total = await CommentService(db).list_for_project(
        context.project, limit=pagination.limit, offset=pagination.offset
    )
    return Page.build(items, total, pagination)


@router.post("/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def comment_project(data: CommentCreate, context: ProjectContributor, db: DBSession):
    comment = await CommentService(db).create(context.project, data, context.tenant.user.user_id)
    await db.commit()
    return comment


@router.post(
    "/tasks/{number}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED
)
async def comment_task(
    number: TaskNumber, data: CommentCreate, context: ProjectContributor, db: DBSession
):
    try:
        comment = await CommentService(db).create(
            context.project, data, context.tenant.user.user_id, task_number=number
        )
    except TaskNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    await db.commit()
    return comment


@router.patch("/comments/{comment_id}", response_model=CommentRead)
async def update_comment(
    comment_id: uuid.UUID, data: CommentUpdate, context: ProjectContributor, db: DBSession
):
    """Only its author edits a comment."""
    try:
        comment = await CommentService(db).update(
            context.project, comment_id, data, context.tenant.user.user_id
        )
    except CommentNotFound:
        raise _comment_not_found()
    except NotCommentAuthor:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Only its author can edit a comment"
        )
    await db.commit()
    return comment


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(comment_id: uuid.UUID, context: ProjectContributor, db: DBSession) -> None:
    try:
        await CommentService(db).delete(
            context.project,
            comment_id,
            context.tenant.user.user_id,
            is_admin=context.has_role(ProjectRole.ADMIN),
        )
    except CommentNotFound:
        raise _comment_not_found()
    except NotCommentAuthor:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only its author or a project admin can delete a comment",
        )
    await db.commit()
