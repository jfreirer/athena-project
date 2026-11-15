from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.core.domain_api_client import DomainApiError, DomainApiUnavailable
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectContributor
from app.modules.indexing.embeddings import EmbedderDependency, EmbeddingError

from .effort import Effort
from .schemas import EstimateSuggestion, EstimateSuggestionRequest
from .service import Draft, suggest_estimates

router = APIRouter(tags=["Estimates"])


@router.post("/projects/{project_id}/estimate-suggestions", response_model=EstimateSuggestion)
async def suggest_estimate(
    data: EstimateSuggestionRequest,
    context: ProjectContributor,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    embedder: EmbedderDependency,
    effort: Effort,
):
    """Suggested estimate for a task or bug being created or edited, from similar
    finished work items of the projects the user can see (those of the same project
    weigh more) and the time they really took. Never applied automatically."""
    try:
        [suggestion] = await suggest_estimates(
            db,
            embedder,
            effort,
            [Draft.of(data)],
            organization_id=context.tenant.organization_id,
            visible_project_ids=visible_project_ids,
            project_id=context.project_id,
        )
    except EmbeddingError, DomainApiUnavailable, DomainApiError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The estimate suggestion is temporarily unavailable",
        )
    return suggestion
