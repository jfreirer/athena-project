"""Object storage of the document files (S3-compatible).

The application only talks to ``StorageBackend``: ``S3Storage`` (Garage in
development, a managed service in production) or ``LocalStorage`` (tests, and
development without containers). See docs/rag/storage-plan.md.
"""

import datetime
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import BinaryIO, Protocol
from urllib.parse import quote

# Size of the chunks read from the storage
READ_CHUNK_SIZE = 1024 * 1024


@dataclass(frozen=True, slots=True)
class StoredObject:
    key: str
    size: int
    last_modified: datetime.datetime


class StorageBackend(Protocol):
    async def put(self, key: str, file: BinaryIO, *, content_type: str) -> None:
        """Store ``file`` (read from its current position) under ``key``."""
        ...

    def open(self, key: str) -> AsyncIterator[bytes]:
        """Read an object by chunks (used by the ingestion, never by the browser).
        Raises ``ObjectNotFound`` if it does not exist."""
        ...

    async def delete(self, key: str) -> None:
        """Delete an object. Idempotent: deleting a missing object is not an error."""
        ...

    def list_objects(self, prefix: str) -> AsyncIterator[StoredObject]:
        """Objects whose key starts with ``prefix`` (for the orphan collector)."""
        ...

    async def presigned_download_url(
        self, key: str, *, filename: str, content_type: str, expires_in: int
    ) -> str:
        """Temporary URL to download the object as ``filename``."""
        ...


class ObjectNotFound(Exception):
    def __init__(self, key: str):
        super().__init__(f"Object not found: {key}")
        self.key = key


def document_version_key(
    organization_id: uuid.UUID, document_id: uuid.UUID, document_version_id: uuid.UUID
) -> str:
    """Key of the file of a document version. Never contains the original file name
    (kept only in the database), so it cannot collide nor be manipulated."""
    return (
        f"orgs/{organization_id}/documents/{document_id}/versions/{document_version_id}"
    )


def content_disposition(filename: str) -> str:
    """``attachment`` with the original name: an ASCII fallback plus the UTF-8 name
    (RFC 6266 / 5987), so names with accents or quotes download correctly."""
    fallback = (
        "".join(
            char if char.isascii() and char.isprintable() and char not in '"\\' else "_"
            for char in filename
        )
        or "download"
    )
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"
