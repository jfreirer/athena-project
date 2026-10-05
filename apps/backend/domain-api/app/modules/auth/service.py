from datetime import timedelta

from anyio import to_thread
from jwt import InvalidTokenError
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    decode_jwt,
    encode_jwt,
    verify_dummy_password,
    verify_password,
)
from app.modules.users.models import User
from app.modules.users.service import UserService

from .exceptions import InvalidCredentials, InvalidToken
from .schemas import Token, TokenPayload


class AuthService:

    def __init__(self, db: AsyncSession):
        self.users = UserService(db)

    async def authenticate(self, email: str, password: str) -> User:
        user = await self.users.get_by_email(email)

        if user is None:
            # Same cost as a real verification to avoid user enumeration by timing
            await to_thread.run_sync(verify_dummy_password, password)
            raise InvalidCredentials()

        # Argon2 is CPU-bound: keep it off the event loop
        is_valid, new_hash = await to_thread.run_sync(
            verify_password, password, user.hashed_password
        )
        if not is_valid or user.disabled:
            raise InvalidCredentials()

        if new_hash is not None:
            await self.users.update_password_hash(user, new_hash)

        return user

    def create_access_token(self, user: User) -> Token:
        access_token = encode_jwt(
            {"sub": str(user.user_id)},
            expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        )
        return Token(access_token=access_token, token_type="bearer")

    async def get_user_from_token(self, token: str) -> User:
        try:
            payload = TokenPayload.model_validate(decode_jwt(token))
        except (InvalidTokenError, ValidationError) as exc:
            raise InvalidToken() from exc

        user = await self.users.get_by_id(payload.sub)
        if user is None:
            raise InvalidToken()
        return user
