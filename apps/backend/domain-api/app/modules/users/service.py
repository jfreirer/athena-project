import uuid

from anyio import to_thread
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password

from .exceptions import EmailAlreadyRegistered, OrganizationNotFound
from .models import User
from .repository import UserRepository
from .schemas import UserCreate


def normalize_email(email: str) -> str:
    return email.strip().lower()


class UserService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = UserRepository(db)

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.repository.get_by_id(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return await self.repository.get_by_email(normalize_email(email))

    async def create_user(self, data: UserCreate) -> User:
        email = normalize_email(data.email)

        if await self.repository.get_by_email(email) is not None:
            raise EmailAlreadyRegistered(email)
        if not await self.repository.organization_exists(data.organization_id):
            raise OrganizationNotFound(data.organization_id)

        # Argon2 is CPU-bound: keep it off the event loop
        hashed_password = await to_thread.run_sync(hash_password, data.password)

        user = User(
            email=email,
            full_name=data.full_name,
            organization_id=data.organization_id,
            hashed_password=hashed_password,
        )
        try:
            await self.repository.add(user)
            await self.db.commit()
        except IntegrityError as exc:
            # Concurrent registration with the same email
            await self.db.rollback()
            raise EmailAlreadyRegistered(email) from exc

        await self.db.refresh(user)
        return user

    async def update_password_hash(self, user: User, new_hash: str) -> None:
        user.hashed_password = new_hash
        await self.db.commit()
