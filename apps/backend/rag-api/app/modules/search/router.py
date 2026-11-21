"""Semantic search over everything the user can see: documents of the organization,
of its projects and tasks, and the projects, work items, comments and histories of
core. Used by the AI features and by the search box of the application."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.dependencies import DBSession
from app.core.external_tables import projects
from app.modules.auth.access import ContentAccess
from app.modules.auth.dependencies import AccessibleProjectIds, CurrentTenant
from app.modules.documents.models import Document
from app.modules.indexing.embeddings import EmbedderDependency, EmbeddingError

from .schemas import (
    DocumentRef,
    ProjectRef,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from .service import SearchFilters, hybrid_search

router = APIRouter(tags=["Search"])


def embeddings_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The search service is temporarily unavailable",
    )


@router.post("/search", response_model=SearchResponse)
async def search(
    data: SearchRequest,
    tenant: CurrentTenant,
    db: DBSession,
    visible_project_ids: AccessibleProjectIds,
    embedder: EmbedderDependency,
):
    """The chunks that best answer ``query``, by meaning and by words (codes like ATH-12 or
    error names are found as written), best first. ``similarity`` is the cosine one. Only
    content the user can see: organization content and the projects where the user
    has a role (all of them for organization admins). That includes the "Miembro" role
    (``contributor``): its projects, plus the organization's own documents."""
    if data.project_id is not None and not await ContentAccess(db, tenant).can_read(
        data.project_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    try:
        vector = await embedder.embed_query(data.query)
    except EmbeddingError:
        raise embeddings_unavailable()

    hits = await hybrid_search(
        db,
        vector,
        data.query,
        SearchFilters(
            organization_id=tenant.organization_id,
            visible_project_ids=visible_project_ids,
            source_types=data.source_types,
            project_ids=[data.project_id] if data.project_id else None,
            task_id=data.task_id,
            document_id=data.document_id,
        ),
        embedding_model=embedder.model_id,
        limit=data.limit,
    )
    if data.min_similarity is not None:
        # A chunk with a code of the query (ATH-12) is kept: it is what was asked for
        hits = [hit for hit in hits if hit.similarity >= data.min_similarity or hit.exact]

    project_ids = {hit.project_id for hit in hits if hit.project_id}
    document_ids = {hit.document_id for hit in hits if hit.document_id}
    project_refs = (
        {
            row.project_id: ProjectRef(project_id=row.project_id, key=row.key, name=row.name)
            for row in (
                await db.execute(
                    select(projects.c.project_id, projects.c.key, projects.c.name).where(
                        projects.c.project_id.in_(project_ids)
                    )
                )
            )
        }
        if project_ids
        else {}
    )
    document_refs = (
        {
            row.document_id: DocumentRef(document_id=row.document_id, title=row.title)
            for row in (
                await db.execute(
                    select(Document.document_id, Document.title).where(
                        Document.document_id.in_(document_ids)
                    )
                )
            )
        }
        if document_ids
        else {}
    )

    return SearchResponse(
        results=[
            SearchResult(
                chunk_id=hit.chunk_id,
                source_type=hit.source_type,
                similarity=round(hit.similarity, 4),
                content=hit.content,
                metadata=hit.metadata,
                project=project_refs.get(hit.project_id) if hit.project_id else None,
                task_id=hit.task_id,
                task_key=hit.metadata.get("key") if hit.task_id else None,
                comment_id=hit.comment_id,
                document=document_refs.get(hit.document_id) if hit.document_id else None,
            )
            for hit in hits
        ]
    )
