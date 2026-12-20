"""The settings the workers and the API read while running: the Google API key and whether
indexing is automatic.

They live in rag.app_settings (edited from the Configuración screen) and are cached in memory
for a few seconds, so a change reaches every process (the API and the worker are separate)
without restarting anything. Without a stored key the ``GOOGLE_API_KEY`` environment variable is
used, and automatic indexing is off by default.
"""

import logging
import time
from dataclasses import dataclass
from enum import StrEnum

from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.core.config import settings
from app.core.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

# How long a process trusts what it read before reading again
REFRESH_SECONDS = 5.0


class KeySource(StrEnum):
    DATABASE = "database"
    ENVIRONMENT = "environment"


@dataclass(frozen=True, slots=True)
class Snapshot:
    # Key stored by the superadmin; None: not stored (or it could not be decrypted)
    stored_google_api_key: SecretStr | None = None
    auto_indexing: bool = False

    @property
    def google_api_key(self) -> SecretStr | None:
        """The key in use: the stored one, else the one of the environment."""
        return self.stored_google_api_key or settings.google_api_key

    @property
    def key_source(self) -> KeySource | None:
        if self.stored_google_api_key is not None:
            return KeySource.DATABASE
        return KeySource.ENVIRONMENT if settings.google_api_key is not None else None


_snapshot = Snapshot()
_loaded_at: float | None = None


def current() -> Snapshot:
    """What was read last (the defaults before the first read)."""
    return _snapshot


def google_api_key() -> str | None:
    key = _snapshot.google_api_key
    return key.get_secret_value() if key is not None else None


def reset() -> None:
    """Forget what was read: the next ``refresh`` reads again (also used by tests)."""
    global _snapshot, _loaded_at
    _snapshot, _loaded_at = Snapshot(), None


async def load(db: AsyncSession) -> Snapshot:
    from app.modules.settings.models import AppSetting

    row = (await db.execute(select(AppSetting))).scalar_one_or_none()
    if row is None:
        return Snapshot()
    stored = None
    if row.google_api_key_encrypted:
        plain = secrets.decrypt(row.google_api_key_encrypted)
        stored = SecretStr(plain) if plain else None
    return Snapshot(stored_google_api_key=stored, auto_indexing=row.auto_indexing)


async def refresh(db: AsyncSession | None = None, *, force: bool = False) -> Snapshot:
    """Reads the settings if the last read is older than ``REFRESH_SECONDS`` (or ``force``).
    A database error keeps what was known: a failing read must not stop the application."""
    global _snapshot, _loaded_at
    now = time.monotonic()
    if not force and _loaded_at is not None and now - _loaded_at < REFRESH_SECONDS:
        return _snapshot
    try:
        if db is not None:
            _snapshot = await load(db)
        else:
            async with AsyncSessionLocal() as session:
                _snapshot = await load(session)
        _loaded_at = now
    except Exception:
        logger.exception("Could not read the application settings")
        # Retry on the next call instead of waiting a full interval
        _loaded_at = None
    return _snapshot
