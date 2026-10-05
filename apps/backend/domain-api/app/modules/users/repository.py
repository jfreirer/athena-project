import uuid

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.models import Organization

from .models import User


class UserRepository:
    """Data access for users. Never commits: transactions are owned by the service."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def organization_exists(self, organization_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(exists().where(Organization.organization_id == organization_id))
        )
        return bool(result.scalar())

    async def add(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user
