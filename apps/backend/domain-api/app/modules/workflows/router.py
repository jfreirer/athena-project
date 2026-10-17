import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import DBSession
from app.modules.projects.dependencies import ProjectAdmin, ProjectViewer

from .exceptions import (
    InitialStatusRequired,
    InvalidWorkflowChange,
    StatusInUse,
    StatusNameAlreadyExists,
    StatusNotFound,
)
from .schemas import (
    StatusCreate,
    StatusOrder,
    StatusRead,
    StatusUpdate,
    TransitionRead,
    TransitionsReplace,
    WorkflowRead,
)
from .service import WorkflowService

# Workflow of a project: its statuses and the allowed transitions between them.
# Reading: any project role. Changing it: project admin (or organization admin).
router = APIRouter(
    prefix="/projects/{project_id}/workflow",
    tags=["Workflow"],
)


def _status_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Status not found")


def _name_conflict(exc: StatusNameAlreadyExists) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"A status named '{exc.name}' already exists in this project",
    )


def _unprocessable(exc: InvalidWorkflowChange) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=exc.reason)


@router.get("", response_model=WorkflowRead)
async def get_workflow(context: ProjectViewer, db: DBSession):
    """Statuses in order (with how many tasks are in each) and allowed transitions."""
    return await WorkflowService(db).get_workflow(context.project)


@router.post("/statuses", response_model=StatusRead, status_code=status.HTTP_201_CREATED)
async def create_status(data: StatusCreate, context: ProjectAdmin, db: DBSession):
    """Adds a status at the end of the workflow."""
    try:
        created = await WorkflowService(db).create_status(context.project, data)
    except StatusNameAlreadyExists as exc:
        raise _name_conflict(exc)
    await db.commit()
    return created


# Declared before /statuses/{status_id}
@router.put("/statuses/order", status_code=status.HTTP_204_NO_CONTENT)
async def reorder_statuses(data: StatusOrder, context: ProjectAdmin, db: DBSession) -> None:
    """Sets the order of the statuses (board columns). Must list all of them."""
    try:
        await WorkflowService(db).reorder_statuses(context.project, data.status_ids)
    except InvalidWorkflowChange as exc:
        raise _unprocessable(exc)
    await db.commit()


@router.patch("/statuses/{status_id}", response_model=StatusRead)
async def update_status(
    status_id: uuid.UUID, data: StatusUpdate, context: ProjectAdmin, db: DBSession
):
    try:
        updated = await WorkflowService(db).update_status(context.project, status_id, data)
    except StatusNotFound:
        raise _status_not_found()
    except StatusNameAlreadyExists as exc:
        raise _name_conflict(exc)
    await db.commit()
    return updated


@router.delete("/statuses/{status_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_status(
    status_id: uuid.UUID,
    context: ProjectAdmin,
    db: DBSession,
    move_tasks_to: Annotated[
        uuid.UUID | None,
        Query(description="Status to move the tasks of the deleted status to (required if it has tasks)"),
    ] = None,
) -> None:
    """Deletes a status and its transitions. The initial status cannot be deleted."""
    try:
        await WorkflowService(db).delete_status(
            context.project,
            status_id,
            context.tenant.user.user_id,
            move_tasks_to=move_tasks_to,
        )
    except StatusNotFound:
        raise _status_not_found()
    except InitialStatusRequired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The initial status cannot be deleted: make another status initial first",
        )
    except StatusInUse as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{exc.task_count} tasks are in this status: choose a status to move them to",
        )
    except InvalidWorkflowChange as exc:
        raise _unprocessable(exc)
    await db.commit()


@router.put("/transitions", response_model=list[TransitionRead])
async def replace_transitions(data: TransitionsReplace, context: ProjectAdmin, db: DBSession):
    """Replaces every allowed transition of the project with the ones sent."""
    try:
        transitions = await WorkflowService(db).replace_transitions(
            context.project, data.transitions
        )
    except InvalidWorkflowChange as exc:
        raise _unprocessable(exc)
    await db.commit()
    return transitions
