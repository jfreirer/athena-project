"""Drafts of the planning of a new project (docs/rag/project-planning-plan.md).

Whoever can create projects (organization admins and Project Managers, the ``member``
role), and each one only sees their own drafts. The similar projects the proposal is based
on are only the ones the user can see. The worker generates them: poll the draft until ``ready`` or
``failed``. Applying the planning is done in domain-api (POST /projects/from-plan);
then mark the draft as applied here.
"""

import uuid

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.auth.dependencies import AccessibleProjectIds, ProjectCreator

from .schemas import DraftApplied, DraftCreate, DraftRead
from .service import (
    DraftNotFound,
    InvalidDraftState,
    PlanningService,
    ProjectNotFound,
    TooManyDrafts,
)

router = APIRouter(prefix="/project-plan-drafts", tags=["Project planning"])


def service_of(tenant, db) -> PlanningService:
    return PlanningService(db, tenant.organization_id, tenant.user.user_id)


def not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")


@router.post("", response_model=DraftRead, status_code=status.HTTP_202_ACCEPTED)
async def create_draft(
    data: DraftCreate, tenant: ProjectCreator, db: DBSession, visible_project_ids: AccessibleProjectIds
):
    """Queues a planning proposal for a new project from its description. The key
    and the name are not checked here (domain-api does when creating the project)."""
    try:
        draft = await service_of(tenant, db).create(data, visible_project_ids)
    except TooManyDrafts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many planning proposals requested. Try again later",
        )
    await db.commit()
    return draft


@router.get("", response_model=list[DraftRead])
async def list_open_drafts(tenant: ProjectCreator, db: DBSession):
    """The user's drafts still open (being generated, ready to review or failed),
    newest first: to resume a proposal after leaving its page."""
    return await service_of(tenant, db).list_open()


@router.get("/{draft_id}", response_model=DraftRead)
async def get_draft(draft_id: uuid.UUID, tenant: ProjectCreator, db: DBSession):
    try:
        return await service_of(tenant, db).get(draft_id)
    except DraftNotFound:
        raise not_found()


@router.post("/{draft_id}/discard", response_model=DraftRead)
async def discard_draft(draft_id: uuid.UUID, tenant: ProjectCreator, db: DBSession):
    try:
        draft = await service_of(tenant, db).discard(draft_id)
    except DraftNotFound:
        raise not_found()
    except InvalidDraftState:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The draft was applied")
    await db.commit()
    return draft


@router.post("/{draft_id}/applied", response_model=DraftRead)
async def mark_applied(draft_id: uuid.UUID, data: DraftApplied, tenant: ProjectCreator, db: DBSession):
    """Records that the project was created from this draft (and what was created)."""
    try:
        draft = await service_of(tenant, db).applied(draft_id, data)
    except DraftNotFound:
        raise not_found()
    except ProjectNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    except InvalidDraftState:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The draft is not ready")
    await db.commit()
    return draft
