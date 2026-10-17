import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting
from app.modules.memberships.service import MembershipService
from app.modules.users.models import User
from app.modules.users.service import UserService

from .exceptions import (
    AlreadyTeamMember,
    TeamMemberNotFound,
    TeamNameAlreadyExists,
    TeamNotFound,
    UserNotInOrganization,
)
from .models import Team, TeamMember
from .repository import DEFAULT_TEAM_SORTING, TeamRepository
from .schemas import (
    TeamCreate,
    TeamMemberRead,
    TeamRead,
    TeamSort,
    TeamStats,
    TeamSummaryRead,
    TeamUpdate,
)


def _member_read(user: User, member: TeamMember) -> TeamMemberRead:
    return TeamMemberRead(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        added_at=member.created_at,
        added_by=member.added_by,
    )


class TeamService:
    """Team use cases, always within one organization (tenant).

    A team of another organization is reported as not found. Only flushes:
    the caller (router/script) commits.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = TeamRepository(db)
        self.memberships = MembershipService(db)
        self.users = UserService(db)

    # Teams

    async def list_team_summaries(
        self,
        organization_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[TeamSort] = DEFAULT_TEAM_SORTING,
    ) -> tuple[list[TeamSummaryRead], int]:
        """One page of teams with their number of members, and the total number of
        matching teams. ``search`` filters by name or description."""
        rows = await self.repository.list_with_member_count(
            organization_id, limit=limit, offset=offset, search=search, sorting=sorting
        )
        total = await self.repository.count(organization_id, search)
        items = [
            TeamSummaryRead(**TeamRead.model_validate(team).model_dump(), member_count=count)
            for team, count in rows
        ]
        return items, total

    async def team_stats(self, organization_id: uuid.UUID) -> TeamStats:
        teams, empty_teams, largest, memberships = await self.repository.team_stats(organization_id)
        members_total, without_team = await self.repository.membership_coverage(organization_id)
        return TeamStats(
            teams=teams,
            empty_teams=empty_teams,
            largest_team=largest,
            average_team_size=round(memberships / teams, 1) if teams else 0,
            members_total=members_total,
            members_with_team=members_total - without_team,
            members_without_team=without_team,
        )

    async def get_team(self, team_id: uuid.UUID, organization_id: uuid.UUID) -> Team:
        team = await self.repository.get(team_id, organization_id)
        if team is None:
            raise TeamNotFound(team_id)
        return team

    async def create_team(
        self, organization_id: uuid.UUID, data: TeamCreate, actor_id: uuid.UUID
    ) -> Team:
        if await self.repository.get_by_name(organization_id, data.name) is not None:
            raise TeamNameAlreadyExists(data.name)

        team = Team(
            organization_id=organization_id,
            name=data.name,
            description=data.description,
            # On creation the last editor is the creator (as updated_at == created_at)
            created_by=actor_id,
            updated_by=actor_id,
        )
        try:
            # Savepoint: a concurrent duplicate must not invalidate the caller's transaction
            async with self.db.begin_nested():
                await self.repository.add(team)
        except IntegrityError as exc:
            raise TeamNameAlreadyExists(data.name) from exc

        await self.db.refresh(team)  # load server-side defaults (ids, timestamps)
        return team

    async def update_team(
        self,
        team_id: uuid.UUID,
        organization_id: uuid.UUID,
        data: TeamUpdate,
        actor_id: uuid.UUID,
    ) -> Team:
        team = await self.get_team(team_id, organization_id)
        # Only values that actually differ: a no-op PATCH must not touch updated_by/updated_at
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(team, field) != value
        }
        if not changes:
            return team

        new_name = changes.get("name")
        if new_name is not None:
            existing = await self.repository.get_by_name(organization_id, new_name)
            # Renaming a team to a different casing of its own name is allowed
            if existing is not None and existing.team_id != team.team_id:
                raise TeamNameAlreadyExists(new_name)

        try:
            async with self.db.begin_nested():
                for field, value in changes.items():
                    setattr(team, field, value)
                team.updated_by = actor_id
                await self.db.flush()
        except IntegrityError as exc:
            raise TeamNameAlreadyExists(new_name or team.name) from exc

        await self.db.refresh(team)  # load updated_at
        return team

    async def delete_team(self, team_id: uuid.UUID, organization_id: uuid.UUID) -> None:
        team = await self.get_team(team_id, organization_id)
        await self.repository.delete(team)

    # Members

    async def list_members(
        self, team_id: uuid.UUID, organization_id: uuid.UUID
    ) -> list[TeamMemberRead]:
        await self.get_team(team_id, organization_id)
        rows = await self.repository.list_members(team_id, organization_id)
        return [_member_read(user, member) for user, member in rows]

    async def add_member(
        self,
        team_id: uuid.UUID,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> TeamMemberRead:
        await self.get_team(team_id, organization_id)

        # Early check for a clear error; the composite FK to memberships is the real guarantee
        if await self.memberships.get_membership(user_id, organization_id) is None:
            raise UserNotInOrganization(user_id)
        if await self.repository.get_member(team_id, user_id, organization_id) is not None:
            raise AlreadyTeamMember(user_id, team_id)

        member = TeamMember(
            team_id=team_id,
            user_id=user_id,
            organization_id=organization_id,
            added_by=actor_id,
        )
        try:
            async with self.db.begin_nested():
                await self.repository.add_member(member)
        except IntegrityError as exc:
            # Lost a race: either a concurrent insert of the same member (unique)
            # or the user left the organization meanwhile (FK)
            if await self.repository.get_member(team_id, user_id, organization_id) is not None:
                raise AlreadyTeamMember(user_id, team_id) from exc
            raise UserNotInOrganization(user_id) from exc

        await self.db.refresh(member)
        user = await self.users.get_by_id(user_id)
        assert user is not None  # guaranteed by the FK users <- memberships <- team_members
        return _member_read(user, member)

    async def remove_member(
        self, team_id: uuid.UUID, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> None:
        await self.get_team(team_id, organization_id)
        member = await self.repository.get_member(team_id, user_id, organization_id)
        if member is None:
            raise TeamMemberNotFound(user_id, team_id)
        await self.repository.delete_member(member)
