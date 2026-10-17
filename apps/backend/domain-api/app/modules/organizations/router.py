import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.auth.dependencies import CurrentUser, get_current_active_user
from app.modules.memberships.dependencies import AdminTenant, CurrentTenant, SuperAdmin
from app.modules.memberships.models import MembershipRole
from app.modules.memberships.schemas import (
    MyOrganizationRead,
    OrganizationAdminRead,
    OrganizationSort,
)
from app.modules.memberships.service import MembershipService

from .exceptions import DomainAlreadyInUse, OrganizationNotEmpty, OrganizationNotFound
from .models import Organization
from .schemas import OrganizationCreate, OrganizationRead, OrganizationUpdate
from .service import OrganizationService

router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
    # Every endpoint of this router requires an authenticated, active user
    dependencies=[Depends(get_current_active_user)],
)


def _organization_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")


def _domain_conflict(exc: DomainAlreadyInUse) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"The domain '{exc.domain}' is already used by another organization",
    )


def _with_role(organization: Organization, role: MembershipRole | None) -> MyOrganizationRead:
    return MyOrganizationRead(
        **OrganizationRead.model_validate(organization).model_dump(),
        role=role,
    )


@router.get("", response_model=list[MyOrganizationRead])
async def list_my_organizations(current_user: CurrentUser, db: DBSession):
    """Organizations the current user belongs to, with the user's role in each one.

    A superadmin gets every organization (``role`` is null where it is not a member).
    """
    return await MembershipService(db).list_my_organizations(current_user)


@router.get("/all", response_model=Page[OrganizationAdminRead])
async def list_all_organizations(
    superadmin: SuperAdmin,
    pagination: Pagination,
    db: DBSession,
    sorting: Annotated[
        Sorting[OrganizationSort], Depends(sorting_params(OrganizationSort, OrganizationSort.NAME))
    ],
    search: SearchTerm = None,
):
    """Superadmin only. Every organization of the platform, one page at a time, with
    the superadmin's role in each one and its number of members. ``search`` filters
    by name or domain; by default they are sorted by name.

    ``GET /organizations`` keeps returning the full list (organization switcher)."""
    items, total = await MembershipService(db).list_all_organizations(
        superadmin,
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
        sorting=sorting,
    )
    return Page.build(items, total, pagination)


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_organization(data: OrganizationCreate, _: SuperAdmin, db: DBSession):
    """Superadmin only. The new organization has no members: add its first admin
    through ``POST /members`` with the new ``X-Organization-Id``."""
    try:
        organization = await OrganizationService(db).create(data)
    except DomainAlreadyInUse as exc:
        raise _domain_conflict(exc)
    await db.commit()
    return organization


@router.get("/current", response_model=MyOrganizationRead)
async def get_current_organization(tenant: CurrentTenant, db: DBSession):
    """Active organization (``X-Organization-Id`` header) with the current user's role."""
    try:
        organization = await OrganizationService(db).get(tenant.organization_id)
    except OrganizationNotFound:
        raise _organization_not_found()
    return _with_role(organization, tenant.role)


@router.patch("/current", response_model=MyOrganizationRead)
async def update_current_organization(data: OrganizationUpdate, tenant: AdminTenant, db: DBSession):
    """Admin of the active organization (or superadmin)."""
    try:
        organization = await OrganizationService(db).update(tenant.organization_id, data)
    except OrganizationNotFound:
        raise _organization_not_found()
    except DomainAlreadyInUse as exc:
        raise _domain_conflict(exc)
    await db.commit()
    return _with_role(organization, tenant.role)


@router.delete("/{organization_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_organization(organization_id: uuid.UUID, _: SuperAdmin, db: DBSession) -> None:
    """Superadmin only. The organization must be empty (no members, teams...)."""
    try:
        await OrganizationService(db).delete(organization_id)
    except OrganizationNotFound:
        raise _organization_not_found()
    except OrganizationNotEmpty:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The organization still has members or data: remove them first",
        )
    await db.commit()
