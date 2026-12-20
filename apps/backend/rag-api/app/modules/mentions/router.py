import uuid

from fastapi import APIRouter

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectViewer

from .schemas import Mention
from .service import mentions_of

router = APIRouter(tags=["Mentions"])


@router.get("/projects/{project_id}/tasks/{task_id}/mentions", response_model=list[Mention])
async def get_mentions(
    task_id: uuid.UUID,
    context: ProjectViewer,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
):
    """Tasks and comments that name this item by its key, from the projects the user can see.
    Read only: nothing is saved or sent to a language model."""
    return await mentions_of(
        db,
        organization_id=context.tenant.organization_id,
        visible_project_ids=visible_project_ids,
        task_id=task_id,
    )
