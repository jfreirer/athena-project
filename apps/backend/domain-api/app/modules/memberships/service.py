import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.schemas import OrganizationRead
from app.modules.organizations.service import OrganizationService

from .exceptions import AlreadyMember, OrganizationNotFound
from .models import Membership, MembershipRole
from .repository import MembershipRepository
from .schemas import MyOrganizationRead


class MembershipService:
    """Membership use cases. Only flushes: the caller (router/script) commits."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = MembershipRepository(db)
        self.organizations = OrganizationService(db)

    async def get_membership(
        self, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> Membership | None:
        return await self.repository.get(user_id, organization_id)

    async def list_my_organizations(self, user_id: uuid.UUID) -> list[MyOrganizationRead]:
        rows = await self.repository.list_organizations_for_user(user_id)
        return [
            MyOrganizationRead(**OrganizationRead.model_validate(organization).model_dump(), role=role)
            for organization, role in rows
        ]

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
