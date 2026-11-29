import datetime
import uuid
from collections.abc import Sequence

from sqlalchemy import Row, and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting, SortOrder, contains, order_by

from app.modules.organizations.models import Organization
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import User

from .models import Membership, MembershipRole
from .schemas import MemberSort, OrganizationSort

_member_name = func.lower(func.coalesce(User.full_name, User.email))

MEMBER_SORT_COLUMNS = {
    MemberSort.NAME: (_member_name, func.lower(User.email)),
    MemberSort.EMAIL: func.lower(User.email),
    # Ties: by name inside each role
    MemberSort.ROLE: (Membership.role, _member_name),
    MemberSort.JOINED_AT: Membership.created_at,
}

DEFAULT_MEMBER_SORTING = Sorting(MemberSort.NAME, SortOrder.ASC)
DEFAULT_ORGANIZATION_SORTING = Sorting(OrganizationSort.NAME, SortOrder.ASC)


def _member_search(search: str | None):
    return contains(search, User.email, User.full_name)


def _organization_search(search: str | None):
    return contains(search, Organization.name, Organization.description)


class MembershipRepository:
    """Data access for memberships. Never commits: transactions are owned by the caller."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, user_id: uuid.UUID, organization_id: uuid.UUID) -> Membership | None:
        result = await self.db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == organization_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_organizations_for_user(
        self, user_id: uuid.UUID
    ) -> Sequence[Row[tuple[Organization, MembershipRole]]]:
        result = await self.db.execute(
            select(Organization, Membership.role)
            .join(Membership, Membership.organization_id == Organization.organization_id)
            .where(Membership.user_id == user_id)
            .order_by(Organization.name)
        )
        return result.all()

    async def list_all_organizations_with_role(
        self, user_id: uuid.UUID
    ) -> Sequence[Row[tuple[Organization, MembershipRole | None]]]:
        """Every organization (cross-tenant) with the user's role, or None where it
        is not a member. Only for superadmins."""
        result = await self.db.execute(
            select(Organization, Membership.role)
            .outerjoin(
                Membership,
                and_(
                    Membership.organization_id == Organization.organization_id,
                    Membership.user_id == user_id,
                ),
            )
            .order_by(Organization.name)
        )
        return result.all()

    async def list_all_organizations_page(
        self,
        user_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[OrganizationSort] = DEFAULT_ORGANIZATION_SORTING,
    ) -> Sequence[Row[tuple[Organization, MembershipRole | None, int]]]:
        """One page of every organization (cross-tenant) with the user's role in it
        (None where it is not a member) and its number of members. ``search``: name
        or description contains it. Only for superadmins."""
        member_count = (
            select(func.count())
            .where(Membership.organization_id == Organization.organization_id)
            .scalar_subquery()
        )
        own_role = (
            select(Membership.role)
            .where(
                Membership.organization_id == Organization.organization_id,
                Membership.user_id == user_id,
            )
            .scalar_subquery()
        )
        name = func.lower(Organization.name)
        columns = {
            OrganizationSort.NAME: name,
            OrganizationSort.DESCRIPTION: (func.lower(Organization.description), name),
            OrganizationSort.MEMBER_COUNT: (member_count, name),
            OrganizationSort.CREATED_AT: Organization.created_at,
        }
        result = await self.db.execute(
            select(Organization, own_role, member_count)
            .where(_organization_search(search))
            # organization_id breaks ties so pages are stable
            .order_by(
                *order_by(columns[sorting.sort], sorting.order, Organization.organization_id)
            )
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count_organizations(self, search: str | None = None) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Organization).where(_organization_search(search))
        )
        return result.scalar_one()

    async def list_members(
        self,
        organization_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[MemberSort] = DEFAULT_MEMBER_SORTING,
    ) -> Sequence[Row[tuple[User, Membership]]]:
        result = await self.db.execute(
            select(User, Membership)
            .join(Membership, Membership.user_id == User.user_id)
            .where(Membership.organization_id == organization_id, _member_search(search))
            # user_id breaks ties so pages are stable (no row shown twice or skipped)
            .order_by(*order_by(MEMBER_SORT_COLUMNS[sorting.sort], sorting.order, User.user_id))
            .limit(limit)
            .offset(offset)
        )
        return result.all()

    async def count_members(self, organization_id: uuid.UUID, search: str | None = None) -> int:
        result = await self.db.execute(
            select(func.count())
            .select_from(Membership)
            .join(User, User.user_id == Membership.user_id)
            .where(Membership.organization_id == organization_id, _member_search(search))
        )
        return result.scalar_one()

    async def list_member_teams(
        self, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> Sequence[Row[tuple[Team, datetime.datetime]]]:
        """Teams of the organization the user belongs to, ordered by name, with the
        date it was added to each one."""
        result = await self.db.execute(
            select(Team, TeamMember.created_at)
            .join(
                TeamMember,
                (TeamMember.team_id == Team.team_id)
                & (TeamMember.organization_id == Team.organization_id),
            )
            .where(TeamMember.organization_id == organization_id, TeamMember.user_id == user_id)
            .order_by(func.lower(Team.name), Team.team_id)
        )
        return result.all()

    async def list_teams_of_members(
        self, organization_id: uuid.UUID, user_ids: Sequence[uuid.UUID]
    ) -> Sequence[Row[tuple[uuid.UUID, Team, datetime.datetime]]]:
        """Teams of the organization of each of these users, with the date each was added."""
        if not user_ids:
            return []
        result = await self.db.execute(
            select(TeamMember.user_id, Team, TeamMember.created_at)
            .join(
                Team,
                (TeamMember.team_id == Team.team_id)
                & (TeamMember.organization_id == Team.organization_id),
            )
            .where(
                TeamMember.organization_id == organization_id,
                TeamMember.user_id.in_(user_ids),
            )
            .order_by(func.lower(Team.name), Team.team_id)
        )
        return result.all()

    async def member_stats(
        self, organization_id: uuid.UUID, joined_since: datetime.datetime
    ) -> Row[tuple[int, int, int, int, int]]:
        """Aggregates over every member of the organization, in a single query:
        total, admins, members, disabled and joined since ``joined_since``."""
        result = await self.db.execute(
            select(
                func.count(),
                func.count().filter(Membership.role == MembershipRole.ADMIN),
                func.count().filter(Membership.role == MembershipRole.MEMBER),
                func.count().filter(User.disabled),
                func.count().filter(Membership.created_at >= joined_since),
            )
            .select_from(Membership)
            .join(User, User.user_id == Membership.user_id)
            .where(Membership.organization_id == organization_id)
        )
        return result.one()

    async def lock_admin_user_ids(self, organization_id: uuid.UUID) -> set[uuid.UUID]:
        """Admins of the organization, locking their rows until the transaction ends.

        Serializes concurrent demotions/removals so they cannot leave the
        organization without admins.
        """
        result = await self.db.execute(
            select(Membership.user_id)
            .where(
                Membership.organization_id == organization_id,
                Membership.role == MembershipRole.ADMIN,
            )
            .with_for_update()
        )
        return set(result.scalars().all())

    async def add(self, membership: Membership) -> Membership:
        self.db.add(membership)
        await self.db.flush()
        return membership

    async def delete(self, membership: Membership) -> None:
        # Team memberships in the organization are removed by the database (ON DELETE CASCADE)
        await self.db.delete(membership)
        await self.db.flush()
