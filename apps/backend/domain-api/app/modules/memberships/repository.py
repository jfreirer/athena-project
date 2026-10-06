import uuid
from collections.abc import Sequence

from sqlalchemy import Row, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import Organization

from .models import Membership, MembershipRole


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

    async def add(self, membership: Membership) -> Membership:
        self.db.add(membership)
        await self.db.flush()
        return membership
