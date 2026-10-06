import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from .models import Organization
from .repository import OrganizationRepository


class OrganizationService:

    def __init__(self, db: AsyncSession):
        self.repository = OrganizationRepository(db)

    async def get_all(self):
        return await self.repository.get_all()

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.repository.get_by_id(organization_id)
