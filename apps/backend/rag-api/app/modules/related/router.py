import uuid

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.core.domain_api_client import DomainApiError, DomainApiUnavailable
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectViewer
from app.modules.estimates.effort import Effort

from .schemas import RelatedItems
from .service import related_items

router = APIRouter(tags=["Related"])


@router.get("/projects/{project_id}/tasks/{task_id}/related", response_model=RelatedItems)
async def get_related(
    task_id: uuid.UUID,
    context: ProjectViewer,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    effort: Effort,
):
    """Similar tasks and documents of a saved work item, from the projects the user can
    see. Read only: nothing is saved or sent to a language model."""
    try:
        return await related_items(
            db,
            effort,
            organization_id=context.tenant.organization_id,
            visible_project_ids=visible_project_ids,
            task_id=task_id,
        )
    except DomainApiUnavailable, DomainApiError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The related items are temporarily unavailable",
        )
