import uuid
from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting, SortOrder, contains, order_by
from app.modules.memberships.models import Membership
from app.modules.users.models import User

from .models import Team, TeamMember
from .schemas import TeamSort

DEFAULT_TEAM_SORTING = Sorting(TeamSort.NAME, SortOrder.ASC)


def _team_search(search: str | None):
    return contains(search, Team.name, Team.description)


class TeamRepository:
    """Data access for teams and their members.

    Every query filters by organization_id (tenant isolation). Never commits:
    transactions are owned by the caller.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    # Teams

    async def list_with_member_count(
        self,
        organization_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[TeamSort] = DEFAULT_TEAM_SORTING,
    ) -> Sequence[Row[tuple[Team, int]]]:
        """One page of teams, each with its number of members. ``search``: name or
        description contains it."""
        member_count = (
            select(func.count())
            .where(
                TeamMember.team_id == Team.team_id,
                TeamMember.organization_id == Team.organization_id,
            )
            .scalar_subquery()
        )
        name = func.lower(Team.name)
        columns = {
            TeamSort.NAME: name,
            TeamSort.MEMBER_COUNT: (member_count, name),
            TeamSort.CREATED_AT: Team.created_at,
        }
        result = await self.db.execute(
            select(Team, member_count)
            .where(Team.organization_id == organization_id, _team_search(search))
            # team_id breaks ties so pages are stable
            .order_by(*order_by(columns[sorting.sort], sorting.order, Team.team_id))
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count(self, organization_id: uuid.UUID, search: str | None = None) -> int:
        result = await self.db.execute(
            select(func.count()).where(
                Team.organization_id == organization_id, _team_search(search)
            )
        )
        return result.scalar_one()

    async def team_stats(self, organization_id: uuid.UUID) -> Row[tuple[int, int, int, int]]:
        """Teams, empty teams, size of the largest team and total team memberships."""
        sizes = (
            select(func.count(TeamMember.team_member_id).label("size"))
            .select_from(Team)
            .outerjoin(
                TeamMember,
                (TeamMember.team_id == Team.team_id)
                & (TeamMember.organization_id == Team.organization_id),
            )
            .where(Team.organization_id == organization_id)
            .group_by(Team.team_id)
            .subquery()
        )
        result = await self.db.execute(
            select(
                func.count(),
                func.count().filter(sizes.c.size == 0),
                func.coalesce(func.max(sizes.c.size), 0),
                func.coalesce(func.sum(sizes.c.size), 0),
            ).select_from(sizes)
        )
        return result.one()

    async def membership_coverage(self, organization_id: uuid.UUID) -> Row[tuple[int, int]]:
        """Members of the organization and how many of them belong to no team."""
        in_a_team = (
            select(TeamMember.team_member_id)
            .where(
                TeamMember.user_id == Membership.user_id,
                TeamMember.organization_id == Membership.organization_id,
            )
            .exists()
        )
        result = await self.db.execute(
            select(func.count(), func.count().filter(~in_a_team)).where(
                Membership.organization_id == organization_id
            )
        )
        return result.one()

    async def get(self, team_id: uuid.UUID, organization_id: uuid.UUID) -> Team | None:
        result = await self.db.execute(
            select(Team).where(
                Team.team_id == team_id,
                Team.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, organization_id: uuid.UUID, name: str) -> Team | None:
        """Case-insensitive lookup, consistent with uq_teams_organization_name."""
        result = await self.db.execute(
            select(Team).where(
                Team.organization_id == organization_id,
                func.lower(Team.name) == name.lower(),
            )
        )
        return result.scalar_one_or_none()

    async def add(self, team: Team) -> Team:
        self.db.add(team)
        await self.db.flush()
        return team

    async def delete(self, team: Team) -> None:
        # Members are removed by the database (ON DELETE CASCADE)
        await self.db.delete(team)
        await self.db.flush()

    # Members

    async def list_members(
        self, team_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Sequence[Row[tuple[User, TeamMember]]]:
        result = await self.db.execute(
            select(User, TeamMember)
            .join(TeamMember, TeamMember.user_id == User.user_id)
            .where(
                TeamMember.team_id == team_id,
                TeamMember.organization_id == organization_id,
            )
            .order_by(func.lower(func.coalesce(User.full_name, User.email)), User.email)
        )
        return result.all()

    async def get_member(
        self, team_id: uuid.UUID, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> TeamMember | None:
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id,
                TeamMember.user_id == user_id,
                TeamMember.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_member(self, member: TeamMember) -> TeamMember:
        self.db.add(member)
        await self.db.flush()
        return member

    async def delete_member(self, member: TeamMember) -> None:
        await self.db.delete(member)
        await self.db.flush()
