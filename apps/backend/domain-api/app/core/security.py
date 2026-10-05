"""Pure cryptographic helpers: password hashing and JWT encoding/decoding.

This module must stay free of FastAPI and domain models so it can be reused
from any layer (services, CLI scripts, other services validating the same JWT).
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

# Argon2id with pwdlib's recommended parameters
_password_hash = PasswordHash.recommended()

# Used to spend the same time verifying when the user does not exist (timing attacks)
_DUMMY_HASH = _password_hash.hash("dummy-password-for-timing-attacks")


# PASSWORDS

def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> tuple[bool, str | None]:
    """Verify a password against its hash.

    Returns ``(is_valid, new_hash)``. ``new_hash`` is not ``None`` when the stored
    hash uses outdated parameters/algorithm and should be replaced.
    """
    return _password_hash.verify_and_update(plain_password, hashed_password)


def verify_dummy_password(plain_password: str) -> None:
    """Run a password verification against a dummy hash to equalize response times."""
    _password_hash.verify(plain_password, _DUMMY_HASH)


# JWT

def encode_jwt(claims: dict[str, Any], expires_delta: timedelta) -> str:
    """Sign ``claims`` as a JWT, adding the ``iat`` and ``exp`` registered claims."""
    now = datetime.now(UTC)
    to_encode = {**claims, "iat": now, "exp": now + expires_delta}
    return jwt.encode(
        to_encode,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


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
