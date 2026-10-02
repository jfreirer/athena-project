from typing import Annotated
import datetime
import uuid
from fastapi import Depends
from app.modules.users.schemas import User

from app.core import database, security


async def get_db():
    async with database.AsyncSessionLocal() as session:
        yield session


async def get_token(token: Annotated[str, Depends(security.oauth2_scheme)]) -> str:
    return token


def fake_decode_token(token):
    return User(
        id=uuid.uuid7(),
        username=token + "fakedecoded",
        email="john@example.com",
        full_name="John Doe",
        disabled=False,
        created_at=datetime.datetime.utcnow(),
        updated_at=datetime.datetime.utcnow()
    )


async def get_current_user(token: Annotated[str, Depends(security.oauth2_scheme)]):
    user = fake_decode_token(token)
    return user
