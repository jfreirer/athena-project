import datetime
import uuid

from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Claims expected in our access tokens."""

    sub: uuid.UUID  # user_id
    exp: datetime.datetime
    iat: datetime.datetime
