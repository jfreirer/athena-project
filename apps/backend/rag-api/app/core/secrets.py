"""Encryption at rest of secrets stored in the database (e.g. the Google API key).

Fernet (AES-128-CBC + HMAC) with a key derived from ``JWT_SECRET_KEY``, which both services
already share and keep out of the database. Rotating that secret makes what was stored
unreadable: ``decrypt`` returns None and the secret has to be entered again.
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

_CONTEXT = b"athena-rag-api-settings-v1:"


def _fernet() -> Fernet:
    digest = hashlib.sha256(_CONTEXT + settings.jwt_secret_key.get_secret_value().encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(token: str) -> str | None:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return None
