import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Organization


class OrganizationRepository:
    """Data access for organizations. Never commits: transactions are owned by the caller."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self) -> Sequence[Organization]:
        """Every organization (cross-tenant): only for superadmin use cases."""
        result = await self.db.execute(select(Organization).order_by(func.lower(Organization.name)))
        return result.scalars().all()

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.db.get(Organization, organization_id)

    async def get_by_domain(self, domain: str) -> Organization | None:
        result = await self.db.execute(select(Organization).where(Organization.domain == domain))
        return result.scalar_one_or_none()

    async def add(self, organization: Organization) -> Organization:
        self.db.add(organization)
        await self.db.flush()
        return organization

    async def delete(self, organization: Organization) -> None:
        # Tenant-scoped rows reference the organization with ON DELETE RESTRICT
        await self.db.delete(organization)
        await self.db.flush()
