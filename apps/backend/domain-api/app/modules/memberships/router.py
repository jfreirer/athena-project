import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.users.exceptions import EmailAlreadyRegistered

from .dependencies import AdminTenant, OrganizationReader
from .exceptions import (
    AlreadyMember,
    LastAdmin,
    MembershipNotFound,
    SuperadminRequired,
    UserNotFound,
)
from .schemas import (
    MemberAdd,
    MemberSort,
    MemberStats,
    MemberUpdate,
    OrganizationMemberDetail,
    OrganizationMemberRead,
)
from .service import MembershipService

# Members of the active organization (X-Organization-Id).
# Reading: member (Project Manager) or admin, not the contributor ("Miembro"). Writing: admin.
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


def _superadmin_required() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only a superadmin can create, edit or remove a superadmin",
    )


def _already_member() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="User is already a member of this organization",
    )


@router.get("", response_model=Page[OrganizationMemberDetail])
async def list_members(
    tenant: OrganizationReader,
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
async def get_member_stats(tenant: OrganizationReader, db: DBSession):
    """KPIs over every member of the active organization (counts by role, status...)."""
    return await MembershipService(db).member_stats(tenant.organization_id)


# Declared after /stats: "stats" is not a UUID, but keep static paths first anyway
@router.get("/{user_id}", response_model=OrganizationMemberDetail)
async def get_member(user_id: uuid.UUID, tenant: OrganizationReader, db: DBSession):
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
    and the user is created (user + membership in one transaction). ``is_superadmin``
    creates a superadmin account and is only allowed to a superadmin."""
    try:
        member = await MembershipService(db).add_member_by_email(
            tenant.organization_id, data, actor_is_superadmin=tenant.is_superadmin
        )
    except SuperadminRequired:
        raise _superadmin_required()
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
async def update_member(user_id: uuid.UUID, data: MemberUpdate, tenant: AdminTenant, db: DBSession):
    """Changes the role and/or the display name of a member, all or nothing.

    An admin edits the members of its own organization; a superadmin those of any
    organization (the one in ``X-Organization-Id``). A superadmin account can only be edited
    by a superadmin. The name is the one of the user's
    account, so it also changes in their other organizations; the email and the
    password are not touched. Demoting the last admin is only allowed to a superadmin."""
    try:
        member = await MembershipService(db).update_member(
            tenant.organization_id,
            user_id,
            data.model_dump(exclude_unset=True),
            allow_without_admin=tenant.is_superadmin,
            actor_is_superadmin=tenant.is_superadmin,
        )
    except SuperadminRequired:
        raise _superadmin_required()
    except MembershipNotFound:
        raise _member_not_found()
    except LastAdmin:
        raise _last_admin()
    await db.commit()
    return member


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(user_id: uuid.UUID, tenant: AdminTenant, db: DBSession) -> None:
    """Removes the user from the organization (and from its teams). The user account
    is kept. Removing the last admin, or a superadmin account, is only allowed to a
    superadmin."""
    try:
        await MembershipService(db).remove_member(
            tenant.organization_id,
            user_id,
            actor_id=tenant.user.user_id,
            allow_without_admin=tenant.is_superadmin,
            actor_is_superadmin=tenant.is_superadmin,
        )
    except SuperadminRequired:
        raise _superadmin_required()
    except MembershipNotFound:
        raise _member_not_found()
    except LastAdmin:
        raise _last_admin()
    await db.commit()
