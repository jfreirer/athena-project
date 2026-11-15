import uuid

from anyio import to_thread
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password

from .exceptions import CurrentPasswordRequired, EmailAlreadyRegistered, IncorrectPassword
from .models import User
from .repository import UserRepository
from .schemas import PasswordChange, ProfileUpdate, UserCreate


def normalize_email(email: str) -> str:
    return email.strip().lower()


class UserService:
    """User use cases. Only flushes: the caller (router/script) commits."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = UserRepository(db)

    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return await self.repository.get_by_id(user_id)

    async def get_by_email(self, email: str) -> User | None:
        return await self.repository.get_by_email(normalize_email(email))

    async def create_user(self, data: UserCreate, *, is_superadmin: bool = False) -> User:
        email = normalize_email(data.email)

        if await self.repository.get_by_email(email) is not None:
            raise EmailAlreadyRegistered(email)

        # Argon2 is CPU-bound: keep it off the event loop
        hashed_password = await to_thread.run_sync(hash_password, data.password)

        user = User(
            email=email,
            full_name=data.full_name,
            hashed_password=hashed_password,
            is_superadmin=is_superadmin,
        )
        try:
            # Savepoint: a concurrent duplicate must not invalidate the caller's transaction
            async with self.db.begin_nested():
                await self.repository.add(user)
        except IntegrityError as exc:
            raise EmailAlreadyRegistered(email) from exc

        await self.db.refresh(user)  # load server-side defaults (ids, timestamps)
        return user

    async def update_profile(self, user: User, data: ProfileUpdate) -> User:
        """The user edits its own profile. Only values that actually change are written."""
        changes = data.model_dump(exclude_unset=True, exclude={"current_password"})
        if "email" in changes:
            changes["email"] = normalize_email(changes["email"])
        changes = {field: value for field, value in changes.items() if getattr(user, field) != value}
        if not changes:
            return user

        new_email = changes.get("email")
        if new_email is not None:
            # The email is the login identifier: confirm it is really the account owner
            if not data.current_password:
                raise CurrentPasswordRequired()
            await self._verify_current_password(user, data.current_password)
            existing = await self.repository.get_by_email(new_email)
            if existing is not None and existing.user_id != user.user_id:
                raise EmailAlreadyRegistered(new_email)

        try:
            async with self.db.begin_nested():
                for field, value in changes.items():
                    setattr(user, field, value)
                await self.db.flush()
        except IntegrityError as exc:
            raise EmailAlreadyRegistered(new_email or user.email) from exc

        await self.db.refresh(user)  # load updated_at
        return user

    async def change_password(self, user: User, data: PasswordChange) -> None:
        await self._verify_current_password(user, data.current_password)
        # Argon2 is CPU-bound: keep it off the event loop
        user.hashed_password = await to_thread.run_sync(hash_password, data.new_password)
        await self.db.flush()

    async def _verify_current_password(self, user: User, password: str) -> None:
        is_valid, _ = await to_thread.run_sync(verify_password, password, user.hashed_password)
        if not is_valid:
            raise IncorrectPassword()

    async def update_password_hash(self, user: User, new_hash: str) -> None:
        user.hashed_password = new_hash
        await self.db.flush()

    async def set_superadmin(self, user: User, value: bool) -> None:
        """Grant/revoke the platform role of an existing account. Only reachable from the CLI:
        the API can create a superadmin account (``MemberAdd.is_superadmin``, superadmin only)
        but never promotes or demotes an existing one."""
        user.is_superadmin = value
        await self.db.flush()
