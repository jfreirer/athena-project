import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.modules.memberships.dependencies import AdminTenant, OrganizationReader

from .exceptions import (
    AlreadyTeamMember,
    TeamMemberNotFound,
    TeamNameAlreadyExists,
    TeamNotFound,
    UserNotInOrganization,
)
from .schemas import (
    TeamCreate,
    TeamMemberAdd,
    TeamMemberRead,
    TeamRead,
    TeamSort,
    TeamStats,
    TeamSummaryRead,
    TeamUpdate,
)
from .service import TeamService

# Reading teams: any member of the active organization. Writing: admin (or superadmin).
router = APIRouter(
    prefix="/teams",
    tags=["Teams"],
)


def _team_not_found() -> HTTPException:
    # Also returned for teams of other organizations (no cross-tenant enumeration)
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Team not found")


def _team_name_conflict(exc: TeamNameAlreadyExists) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=f"A team named '{exc.name}' already exists in this organization",
    )


# Teams


@router.get("", response_model=Page[TeamSummaryRead])
async def list_teams(
    tenant: OrganizationReader,
    pagination: Pagination,
    db: DBSession,
    sorting: Annotated[Sorting[TeamSort], Depends(sorting_params(TeamSort, TeamSort.NAME))],
    search: SearchTerm = None,
):
    """Teams of the active organization with their number of members. ``search``
    filters by name or description; by default they are sorted by name."""
    items, total = await TeamService(db).list_team_summaries(
        tenant.organization_id,
        limit=pagination.limit,
        offset=pagination.offset,
        search=search,
        sorting=sorting,
    )
    return Page.build(items, total, pagination)


# Declared before /{team_id}: otherwise "stats" would be parsed as a team id
@router.get("/stats", response_model=TeamStats)
async def get_team_stats(tenant: OrganizationReader, db: DBSession):
    """KPIs of the teams of the active organization (sizes, members without team...)."""
    return await TeamService(db).team_stats(tenant.organization_id)


@router.post("", response_model=TeamRead, status_code=status.HTTP_201_CREATED)
async def create_team(data: TeamCreate, tenant: AdminTenant, db: DBSession):
    try:
        team = await TeamService(db).create_team(
            tenant.organization_id, data, actor_id=tenant.user.user_id
        )
    except TeamNameAlreadyExists as exc:
        raise _team_name_conflict(exc)
    await db.commit()
    return team


@router.get("/{team_id}", response_model=TeamRead)
async def get_team(team_id: uuid.UUID, tenant: OrganizationReader, db: DBSession):
    try:
        return await TeamService(db).get_team(team_id, tenant.organization_id)
    except TeamNotFound:
        raise _team_not_found()


@router.patch("/{team_id}", response_model=TeamRead)
async def update_team(team_id: uuid.UUID, data: TeamUpdate, tenant: AdminTenant, db: DBSession):
    try:
        team = await TeamService(db).update_team(
            team_id, tenant.organization_id, data, actor_id=tenant.user.user_id
        )
    except TeamNotFound:
        raise _team_not_found()
    except TeamNameAlreadyExists as exc:
        raise _team_name_conflict(exc)
    await db.commit()
    return team


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(team_id: uuid.UUID, tenant: AdminTenant, db: DBSession) -> None:
    """Deletes the team and all its memberships."""
    try:
        await TeamService(db).delete_team(team_id, tenant.organization_id)
    except TeamNotFound:
        raise _team_not_found()
    await db.commit()


# Members


@router.get("/{team_id}/members", response_model=list[TeamMemberRead])
async def list_team_members(team_id: uuid.UUID, tenant: OrganizationReader, db: DBSession):
    try:
        return await TeamService(db).list_members(team_id, tenant.organization_id)
    except TeamNotFound:
        raise _team_not_found()


@router.post(
    "/{team_id}/members",
    response_model=TeamMemberRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_team_member(
    team_id: uuid.UUID, data: TeamMemberAdd, tenant: AdminTenant, db: DBSession
):
    """Adds a user to the team. The user must be a member of the active organization."""
    try:
        member = await TeamService(db).add_member(
            team_id, tenant.organization_id, data.user_id, actor_id=tenant.user.user_id
        )
    except TeamNotFound:
        raise _team_not_found()
    except UserNotInOrganization:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="User is not a member of this organization",
        )
    except AlreadyTeamMember:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this team",
        )
    await db.commit()
    return member


@router.delete("/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_team_member(
    team_id: uuid.UUID, user_id: uuid.UUID, tenant: AdminTenant, db: DBSession
) -> None:
    try:
        await TeamService(db).remove_member(team_id, tenant.organization_id, user_id)
    except TeamNotFound:
        raise _team_not_found()
    except TeamMemberNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User is not a member of this team",
        )
    await db.commit()
