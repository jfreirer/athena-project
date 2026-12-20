import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from app.core.runtime_settings import KeySource

# What the Google API keys look like is not validated beyond a sensible length: the format
# is Google's to change.
ApiKey = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=256)]


class GoogleKeyRead(BaseModel):
    """The key is never returned: only whether there is one, where it comes from and its end."""

    configured: bool
    source: KeySource | None
    # Last characters, to recognise it ("…x7Qa")
    hint: str | None


class SettingsRead(BaseModel):
    google_api_key: GoogleKeyRead
    auto_indexing: bool
    updated_at: datetime.datetime | None
    updated_by: str | None


class SettingsUpdate(BaseModel):
    """Fields left out stay as they are. ``google_api_key``: a value sets it, null removes the
    stored one (the environment variable is used again)."""

    google_api_key: ApiKey | None = None
    auto_indexing: bool | None = None

