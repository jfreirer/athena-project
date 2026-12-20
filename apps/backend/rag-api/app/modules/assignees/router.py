from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.core.domain_api_client import DomainApiError, DomainApiUnavailable
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectContributor
from app.modules.indexing.embeddings import EmbedderDependency, EmbeddingError

from .schemas import AssigneeSuggestion, AssigneeSuggestionRequest
from .service import suggest_assignees
from .source import Assignees

router = APIRouter(tags=["Assignees"])


@router.post("/projects/{project_id}/assignee-suggestions", response_model=AssigneeSuggestion)
async def suggest_assignee(
    data: AssigneeSuggestionRequest,
    context: ProjectContributor,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    embedder: EmbedderDependency,
    source: Assignees,
):
    """People who finished similar tasks of the projects the user can see, most of them
    first. Only a suggestion: nobody is assigned by it. Never shows workload."""
    try:
        return await suggest_assignees(
            db,
            embedder,
            source,
            data,
            organization_id=context.tenant.organization_id,
            project_id=context.project_id,
            visible_project_ids=visible_project_ids,
        )
    except EmbeddingError, DomainApiUnavailable, DomainApiError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assignee suggestion is temporarily unavailable",
        )
