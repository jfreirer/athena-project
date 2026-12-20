"""What is indexed and what is not, and the controls over it. Organization admins only
(a superadmin acts on the organization they selected)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.dependencies import DBSession
from app.core.pagination import Page, Pagination
from app.modules.auth.dependencies import AdminTenant

from .admin_schemas import (
    ExclusionInput,
    IndexItem,
    IndexItemSort,
    IndexOverview,
    ItemStatus,
    QueuedResponse,
    ReindexBatchInput,
    ReindexBatchResponse,
    ReindexInput,
    ReindexPendingInput,
)
from app.core.listing import SortOrder
from .admin_service import ExclusionNotFound, IndexAdminService, ItemExcluded, ItemNotFound
from .models import ExclusionScope, SourceType

router = APIRouter(prefix="/indexing", tags=["Indexing"])


def not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")


@router.get("/overview", response_model=IndexOverview)
async def get_overview(tenant: AdminTenant, db: DBSession):
    return await IndexAdminService(db, tenant).overview()


@router.get("/items", response_model=Page[IndexItem])
async def list_items(
    tenant: AdminTenant,
    db: DBSession,
    pagination: Pagination,
    # Omitted: every type together
    source_type: Annotated[SourceType | None, Query()] = None,
    item_status: Annotated[ItemStatus | None, Query(alias="status")] = None,
    search: Annotated[str | None, Query(max_length=255)] = None,
    sort: Annotated[
        IndexItemSort | None,
        Query(description="Field to sort by (the most recently changed first when omitted)"),
    ] = None,
    order: Annotated[SortOrder, Query(description="asc or desc")] = SortOrder.ASC,
):
    items, total = await IndexAdminService(db, tenant).list_items(
        source_type, status=item_status, search=search, pagination=pagination, sort=sort, order=order
    )
    return Page.build(items, total, pagination)


@router.post("/reindex", response_model=QueuedResponse)
async def reindex(data: ReindexInput, tenant: AdminTenant, db: DBSession):
    """Queues one item to be indexed again. If its text did not change nothing is
    embedded again."""
    try:
        queued = await IndexAdminService(db, tenant).reindex(data.source_type, data.item_id)
    except ItemNotFound:
        raise not_found()
    except ItemExcluded:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="The item is excluded from the index"
        )
    return QueuedResponse(queued=queued)


@router.post("/reindex-batch", response_model=ReindexBatchResponse)
async def reindex_batch(data: ReindexBatchInput, tenant: AdminTenant, db: DBSession):
    """Queues the selected items. Excluded and already queued ones are skipped."""
    queued, skipped = await IndexAdminService(db, tenant).reindex_many(
        [(item.source_type, item.item_id) for item in data.items]
    )
    return ReindexBatchResponse(queued=queued, skipped=skipped)


@router.post("/reindex-pending", response_model=QueuedResponse)
async def reindex_pending(data: ReindexPendingInput, tenant: AdminTenant, db: DBSession):
    """Queues everything that is not indexed yet or whose last job failed."""
    return QueuedResponse(queued=await IndexAdminService(db, tenant).reindex_pending(data.source_type))


@router.post("/exclusions", status_code=status.HTTP_204_NO_CONTENT)
async def exclude(data: ExclusionInput, tenant: AdminTenant, db: DBSession) -> Response:
    """Keeps a project, task, comment or document out of the index and removes what was
    indexed. A project covers everything inside it."""
    try:
        await IndexAdminService(db, tenant).exclude(data.scope, data.source_id)
    except ItemNotFound:
        raise not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/exclusions/{scope}/{source_id}", response_model=QueuedResponse)
async def include(scope: ExclusionScope, source_id: uuid.UUID, tenant: AdminTenant, db: DBSession):
    """Brings an excluded item back: it is queued to be indexed."""
    try:
        queued = await IndexAdminService(db, tenant).include(scope, source_id)
    except ExclusionNotFound:
        raise not_found()
    return QueuedResponse(queued=queued)
