import datetime
import uuid
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.listing import Sorting
from app.modules.activity.recorder import record_unassignment
from app.modules.organizations.schemas import OrganizationRead
from app.modules.organizations.service import OrganizationService
from app.modules.teams.models import Team
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService

from .exceptions import (
    AlreadyMember,
    LastAdmin,
    MembershipNotFound,
    OrganizationNotFound,
    SuperadminRequired,
    UserNotFound,
)
from .models import Membership, MembershipRole
from .repository import (
    DEFAULT_MEMBER_SORTING,
    DEFAULT_ORGANIZATION_SORTING,
    MembershipRepository,
)
from .schemas import (
    MemberAdd,
    MemberSort,
    MemberStats,
    MyOrganizationRead,
    MemberTeamRead,
    OrganizationAdminRead,
    OrganizationMemberDetail,
    OrganizationMemberRead,
    OrganizationSort,
)

# Window of the "recently joined" KPI
RECENT_MEMBER_DAYS = 30


def _member_detail(
    user: User, membership: Membership, teams: Sequence[tuple[Team, datetime.datetime]]
) -> OrganizationMemberDetail:
    return OrganizationMemberDetail(
        **_member_read(user, membership).model_dump(),
        teams=[
            MemberTeamRead(
                team_id=team.team_id,
                name=team.name,
                description=team.description,
                added_at=added_at,
            )
            for team, added_at in teams
        ],
    )


def _member_read(user: User, membership: Membership) -> OrganizationMemberRead:
    return OrganizationMemberRead(
        user_id=user.user_id,
        email=user.email,
        full_name=user.full_name,
        disabled=user.disabled,
        is_superadmin=user.is_superadmin,
        role=membership.role,
        joined_at=membership.created_at,
    )


class MembershipService:
    """Membership use cases. Only flushes: the caller (router/script) commits.

    Authorization (who may call each method) is the router's job. The only rule
    enforced here is the domain invariant "an organization keeps at least one
    admin", which a superadmin may bypass with ``allow_without_admin``.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MembershipRepository(db)
        self.organizations = OrganizationService(db)
        self.users = UserService(db)

    async def get_membership(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Membership | None:
        return await self.repository.get(user_id, organization_id)

    async def list_my_organizations(self, user: User) -> list[MyOrganizationRead]:
        """Organizations of the user; every organization for a superadmin."""
        if user.is_superadmin:
            rows = await self.repository.list_all_organizations_with_role(user.user_id)
        else:
            rows = await self.repository.list_organizations_for_user(user.user_id)
        return [
            MyOrganizationRead(**OrganizationRead.model_validate(organization).model_dump(), role=role)
            for organization, role in rows
        ]

    async def list_all_organizations(
        self,
        user: User,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[OrganizationSort] = DEFAULT_ORGANIZATION_SORTING,
    ) -> tuple[list[OrganizationAdminRead], int]:
        """One page of every organization, with member counts. Superadmin only (router).

        ``search`` filters by name or domain (case-insensitive, contains)."""
        rows = await self.repository.list_all_organizations_page(
            user.user_id, limit=limit, offset=offset, search=search, sorting=sorting
        )
        total = await self.repository.count_organizations(search)
        items = [
            OrganizationAdminRead(
                **OrganizationRead.model_validate(organization).model_dump(),
                role=role,
                member_count=member_count,
            )
            for organization, role, member_count in rows
        ]
        return items, total

    async def add_member(
        self,
        user_id: uuid.UUID,
        organization_id: uuid.UUID,
        role: MembershipRole = MembershipRole.MEMBER,
    ) -> Membership:
        if await self.organizations.get_by_id(organization_id) is None:
            raise OrganizationNotFound(organization_id)
        if await self.repository.get(user_id, organization_id) is not None:
            raise AlreadyMember(user_id, organization_id)

        membership = Membership(user_id=user_id, organization_id=organization_id, role=role)
        try:
            # Savepoint: a concurrent duplicate must not invalidate the caller's transaction
            async with self.db.begin_nested():
                await self.repository.add(membership)
        except IntegrityError as exc:
            raise AlreadyMember(user_id, organization_id) from exc

        await self.db.refresh(membership)  # load server-side defaults (ids, timestamps)
        return membership

    # Members of an organization

    async def list_members(
        self,
        organization_id: uuid.UUID,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        sorting: Sorting[MemberSort] = DEFAULT_MEMBER_SORTING,
    ) -> tuple[list[OrganizationMemberDetail], int]:
        """One page of members (by name unless ``sorting`` says otherwise), each with its
        teams, and the total number of matching members.

        ``search`` filters by email or full name (case-insensitive, contains).
        """
        rows = await self.repository.list_members(
            organization_id, limit=limit, offset=offset, search=search, sorting=sorting
        )
        total = await self.repository.count_members(organization_id, search)
        teams: dict[uuid.UUID, list[tuple[Team, datetime.datetime]]] = {}
        for user_id, team, added_at in await self.repository.list_teams_of_members(
            organization_id, [user.user_id for user, _ in rows]
        ):
            teams.setdefault(user_id, []).append((team, added_at))
        return [
            _member_detail(user, membership, teams.get(user.user_id, []))
            for user, membership in rows
        ], total

    async def member_stats(self, organization_id: uuid.UUID) -> MemberStats:
        since = datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=RECENT_MEMBER_DAYS)
        total, admins, members, disabled, recent = await self.repository.member_stats(
            organization_id, since
        )
        return MemberStats(
            total=total,
            admins=admins,
            members=members,
            active=total - disabled,
            disabled=disabled,
            recent=recent,
            recent_days=RECENT_MEMBER_DAYS,
        )

    async def get_member(
        self, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> tuple[User, Membership]:
        membership = await self.repository.get(user_id, organization_id)
        if membership is None:
            raise MembershipNotFound(user_id, organization_id)
        user = await self.users.get_by_id(user_id)
        assert user is not None  # guaranteed by the FK users <- memberships
        return user, membership

    async def teams_of_members(
        self, organization_id: uuid.UUID, user_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[MemberTeamRead]]:
        """The teams of each user (of the organization), by name."""
        teams: dict[uuid.UUID, list[MemberTeamRead]] = {}
        for user_id, team, added_at in await self.repository.list_teams_of_members(
            organization_id, user_ids
        ):
            teams.setdefault(user_id, []).append(
                MemberTeamRead(
                    team_id=team.team_id,
                    name=team.name,
                    description=team.description,
                    added_at=added_at,
                )
            )
        return teams

    async def get_member_detail(
        self, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> OrganizationMemberDetail:
        """A member and the teams of the organization it belongs to."""
        user, membership = await self.get_member(organization_id, user_id)
        rows = await self.repository.list_member_teams(organization_id, user_id)
        return _member_detail(user, membership, rows)

    async def add_member_by_email(
        self, organization_id: uuid.UUID, data: MemberAdd, *, actor_is_superadmin: bool = False
    ) -> OrganizationMemberRead:
        """Adds an existing user, or creates it (requires ``password``) and adds it.

        Only a superadmin may ask for a superadmin account (``SuperadminRequired``
        otherwise, even if the user already exists); for an existing user the flag is
        ignored, as are the name and the password."""
        if data.is_superadmin and not actor_is_superadmin:
            raise SuperadminRequired()
        user = await self.users.get_by_email(data.email)
        if user is None:
            if data.password is None:
                raise UserNotFound(data.email)
            user = await self.users.create_user(
                UserCreate(email=data.email, password=data.password, full_name=data.full_name),
                is_superadmin=data.is_superadmin,
            )

        membership = await self.add_member(user.user_id, organization_id, data.role)
        return _member_read(user, membership)

    async def change_role(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        role: MembershipRole,
        *,
        allow_without_admin: bool = False,
    ) -> OrganizationMemberRead:
        user, membership = await self.get_member(organization_id, user_id)
        if role != MembershipRole.ADMIN and not allow_without_admin:
            await self._ensure_not_last_admin(organization_id, user_id)

        if membership.role != role:
            membership.role = role
            await self.db.flush()
            await self.db.refresh(membership)
        return _member_read(user, membership)

    async def update_member(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        changes: dict[str, Any],
        *,
        allow_without_admin: bool = False,
        actor_is_superadmin: bool = False,
    ) -> OrganizationMemberRead:
        """Changes the role and/or the display name of a member, all or nothing.

        A superadmin account can only be edited by a superadmin (``SuperadminRequired``).

        ``changes`` holds only the fields to change (``role``, ``full_name``). The role
        rule (an organization keeps an admin) is checked before anything is written, so a
        refused role leaves the name untouched. The email is not editable here."""
        user, membership = await self.get_member(organization_id, user_id)
        if user.is_superadmin and not actor_is_superadmin:
            raise SuperadminRequired()

        role = changes.get("role")
        if role is not None and role != MembershipRole.ADMIN and not allow_without_admin:
            await self._ensure_not_last_admin(organization_id, user_id)

        if role is not None and membership.role != role:
            membership.role = role
        if "full_name" in changes and user.full_name != changes["full_name"]:
            user.full_name = changes["full_name"]
        await self.db.flush()
        await self.db.refresh(membership)
        await self.db.refresh(user)  # load updated_at
        return _member_read(user, membership)

    async def remove_member(
        self,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        *,
        actor_id: uuid.UUID,
        allow_without_admin: bool = False,
        actor_is_superadmin: bool = False,
    ) -> None:
        """Removes a member. A superadmin account can only be removed by a superadmin."""
        user, membership = await self.get_member(organization_id, user_id)
        if user.is_superadmin and not actor_is_superadmin:
            raise SuperadminRequired()
        if not allow_without_admin:
            await self._ensure_not_last_admin(organization_id, user_id)
        # The database unassigns its tasks in every project; that goes to their history
        await record_unassignment(self.db, organization_id, user_id, actor_id)
        await self.repository.delete(membership)

    async def _ensure_not_last_admin(self, organization_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Raises LastAdmin if ``user_id`` is the only admin left.

        The admin rows stay locked until the caller's transaction ends, so two
        concurrent requests cannot each remove "the other" admin.
        """
        admins = await self.repository.lock_admin_user_ids(organization_id)
        if admins == {user_id}:
            raise LastAdmin(organization_id)
