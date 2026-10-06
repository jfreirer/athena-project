import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Organization


class OrganizationRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self):
        result = await self.db.execute(
            select(Organization)
        )

        return result.scalars().all()

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.db.get(Organization, organization_id)
