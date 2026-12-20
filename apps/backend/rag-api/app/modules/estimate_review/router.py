import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.core.config import settings
from app.core.dependencies import DBSession
from app.core.domain_api_client import DomainApiError, DomainApiUnavailable
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectViewer
from app.modules.estimates.effort import Effort

from .schemas import ProjectEstimateReview, TaskEstimateReview
from .service import review_project, review_task
from .source import FinishedEstimates

router = APIRouter(tags=["Estimate review"])


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The estimate review is temporarily unavailable",
    )


@router.get(
    "/projects/{project_id}/tasks/{task_id}/estimate-review", response_model=TaskEstimateReview
)
async def get_task_review(
    task_id: uuid.UUID,
    context: ProjectViewer,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    effort: Effort,
):
    """Whether a finished task's estimate is outside the real time of its similar finished
    tasks. Read only."""
    try:
        return await review_task(
            db,
            effort,
            organization_id=context.tenant.organization_id,
            visible_project_ids=visible_project_ids,
            project_id=context.project_id,
            task_id=task_id,
        )
    except DomainApiUnavailable, DomainApiError:
        raise _unavailable()


@router.get("/projects/{project_id}/estimate-review", response_model=ProjectEstimateReview)
async def get_project_review(
    context: ProjectViewer,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    effort: Effort,
    finished: FinishedEstimates,
    limit: int = Query(default=settings.estimate_review_limit, ge=1, le=200),
):
    """Finished tasks of the project whose estimate is outside the real time of their similar
    finished tasks, the farthest first. Read only."""
    try:
        return await review_project(
            db,
            effort,
            finished,
            organization_id=context.tenant.organization_id,
            visible_project_ids=visible_project_ids,
            project_id=context.project_id,
            limit=limit,
        )
    except DomainApiUnavailable, DomainApiError:
        raise _unavailable()
