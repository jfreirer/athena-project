import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.users.exceptions import EmailAlreadyRegistered

from .dependencies import AdminTenant, CurrentTenant
from .exceptions import AlreadyMember, LastAdmin, MembershipNotFound, UserNotFound
from .schemas import (
    MemberAdd,
    MemberRoleUpdate,
    MemberSort,
    MemberStats,
    OrganizationMemberDetail,
    OrganizationMemberRead,
)
from .service import MembershipService

# Members of the active organization (X-Organization-Id).
# Reading: any member. Writing: admin (or superadmin).
router = APIRouter(
    prefix="/members",
    tags=["Members"],
)


def _member_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="User is not a member of this organization",
    )


def _last_admin() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="The organization must keep at least one admin",
    )


def _already_member() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="User is already a member of this organization",
    )


@router.get("", response_model=Page[OrganizationMemberRead])
async def list_members(
    tenant: CurrentTenant,
    pagination: Pagination,
    db: DBSession,
    sorting: Annotated[Sorting[MemberSort], Depends(sorting_params(MemberSort, MemberSort.NAME))],
    search: SearchTerm = None,
):
    """Members of the active organization, one page at a time. ``search`` filters by
    email or full name; by default they are sorted by name."""
    items, total = await MembershipService(db).list_members(
        tenant.organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
        sorting=sorting,
    )
    return Page.build(items, total, pagination)


@router.get("/stats", response_model=MemberStats)
async def get_member_stats(tenant: CurrentTenant, db: DBSession):
    """KPIs over every member of the active organization (counts by role, status...)."""
    return await MembershipService(db).member_stats(tenant.organization_id)


# Declared after /stats: "stats" is not a UUID, but keep static paths first anyway
@router.get("/{user_id}", response_model=OrganizationMemberDetail)
async def get_member(user_id: uuid.UUID, tenant: CurrentTenant, db: DBSession):
    """A member of the active organization and the teams it belongs to.

    404 if the user is not a member of the active organization (same answer whether
    the user exists or not)."""
    try:
        return await MembershipService(db).get_member_detail(tenant.organization_id, user_id)
    except MembershipNotFound:
        raise _member_not_found()


@router.post("", response_model=OrganizationMemberRead, status_code=status.HTTP_201_CREATED)
async def add_member(data: MemberAdd, tenant: AdminTenant, db: DBSession):
    """Adds a user by email. If no user has that email, ``password`` is required
    and the user is created (user + membership in one transaction)."""
    try:
        member = await MembershipService(db).add_member_by_email(tenant.organization_id, data)
    except UserNotFound:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No user with that email: provide a password to create it",
        )
    except AlreadyMember:
        raise _already_member()
    except EmailAlreadyRegistered:
        # Lost a race with a concurrent creation of the same email: retrying adds it
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with that email was just created: try again",
        )
    await db.commit()
    return member


@router.patch("/{user_id}", response_model=OrganizationMemberRead)
async def change_member_role(
    user_id: uuid.UUID, data: MemberRoleUpdate, tenant: AdminTenant, db: DBSession
):
    """Changes the member's role. Demoting the last admin is only allowed to a superadmin."""
    try:
        member = await MembershipService(db).change_role(
            tenant.organization_id,
            user_id,
            data.role,
            allow_without_admin=tenant.is_superadmin,
        )
    except MembershipNotFound:
        raise _member_not_found()
    except LastAdmin:
        raise _last_admin()
    await db.commit()
    return member


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(user_id: uuid.UUID, tenant: AdminTenant, db: DBSession) -> None:
    """Removes the user from the organization (and from its teams). The user account
    is kept. Removing the last admin is only allowed to a superadmin."""
    try:
        await MembershipService(db).remove_member(
            tenant.organization_id,
            user_id,
            actor_id=tenant.user.user_id,
            allow_without_admin=tenant.is_superadmin,
        )
    except MembershipNotFound:
        raise _member_not_found()
    except LastAdmin:
        raise _last_admin()
    await db.commit()
