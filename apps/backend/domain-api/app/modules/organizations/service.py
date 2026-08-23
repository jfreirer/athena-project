from sqlalchemy.ext.asyncio import AsyncSession

from .repository import OrganizationRepository


class OrganizationService:

    def __init__(self, db: AsyncSession):
        self.repository = OrganizationRepository(db)

    async def get_all(self):
        return await self.repository.get_all()
