"""Validation of the access tokens (JWT) issued by domain-api.

rag-api never issues tokens: login and token renewal belong to domain-api. The
rules must stay the same as ``decode_jwt`` in domain-api (app/core/security.py).
"""

from typing import Any

import jwt

from app.core.config import settings


def decode_jwt(token: str) -> dict[str, Any]:
    """Verify signature and expiration and return the raw claims.

    Raises ``jwt.InvalidTokenError`` (or a subclass) if the token is not valid.
    """
    return jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        options={"require": ["exp", "iat", "sub"]},
    )
