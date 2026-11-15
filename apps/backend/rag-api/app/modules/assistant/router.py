from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.core.llm import LLMDependency
from app.modules.auth.dependencies import AccessibleProjectIds, CurrentTenant
from app.modules.indexing.embeddings import EmbedderDependency

from .schemas import QueryInput, QueryResponse
from .service import AssistantService, AssistantUnavailable, ProjectNotFound

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post("/query", response_model=QueryResponse)
async def query(
    data: QueryInput,
    tenant: CurrentTenant,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    embedder: EmbedderDependency,
    llm: LLMDependency,
):
    """Answers a question over the indexed content. Nothing is stored."""
    try:
        return await AssistantService(db, tenant).query(
            query=data.query,
            project_id=data.project_id,
            history=data.history,
            visible_project_ids=visible_project_ids,
            embedder=embedder,
            llm=llm,
        )
    except ProjectNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    except AssistantUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assistant is temporarily unavailable",
        )
