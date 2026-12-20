"""Storage on the local disk, for tests and development without containers.

Downloads go through a rag-api route (``/storage/local/...``) with an HMAC
signature and an expiry, the local equivalent of an S3 presigned URL.
"""

import asyncio
import datetime
import hashlib
import hmac
import shutil
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import BinaryIO
from urllib.parse import urlencode

from .base import READ_CHUNK_SIZE, ObjectNotFound, StoredObject

LOCAL_DOWNLOAD_PREFIX = "/storage/local"


class InvalidSignature(Exception):
    pass


class LocalStorage:
    def __init__(self, root: Path, *, public_url: str, signing_key: bytes):
        self.root = root.resolve()
        self.public_url = public_url.rstrip("/")
        self.signing_key = signing_key

    def path_of(self, key: str) -> Path:
        path = (self.root / key).resolve()
        # Keys are built by the application, but never allow leaving the root
        if not path.is_relative_to(self.root) or path == self.root:
            raise ValueError(f"Invalid storage key: {key}")
        return path

    async def put(self, key: str, file: BinaryIO, *, content_type: str) -> None:
        path = self.path_of(key)

        def write() -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            # Write to a temporary file and rename: readers never see half a file
            partial = path.with_name(f"{path.name}.partial")
            with partial.open("wb") as target:
                shutil.copyfileobj(file, target, READ_CHUNK_SIZE)
            partial.replace(path)

        await asyncio.to_thread(write)

    async def open(self, key: str) -> AsyncIterator[bytes]:
        path = self.path_of(key)
        if not path.is_file():
            raise ObjectNotFound(key)
        with path.open("rb") as source:
            while chunk := await asyncio.to_thread(source.read, READ_CHUNK_SIZE):
                yield chunk

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self.path_of(key).unlink, missing_ok=True)

    async def list_objects(self, prefix: str) -> AsyncIterator[StoredObject]:
        def scan() -> list[StoredObject]:
            if not self.root.exists():
                return []
            objects = []
            for path in self.root.rglob("*"):
                key = path.relative_to(self.root).as_posix()
                if path.is_file() and not key.endswith(".partial") and key.startswith(prefix):
                    stat = path.stat()
                    objects.append(
                        StoredObject(
                            key=key,
                            size=stat.st_size,
                            last_modified=datetime.datetime.fromtimestamp(
                                stat.st_mtime, datetime.UTC
                            ),
                        )
                    )
            return sorted(objects, key=lambda stored: stored.key)

        for stored in await asyncio.to_thread(scan):
            yield stored

    # SIGNED DOWNLOAD LINKS

    def _signature(self, key: str, expires: int, filename: str, content_type: str) -> str:
        message = "\n".join((key, str(expires), filename, content_type)).encode()
        return hmac.new(self.signing_key, message, hashlib.sha256).hexdigest()

    async def presigned_download_url(
        self, key: str, *, filename: str, content_type: str, expires_in: int
    ) -> str:
        expires = int(time.time()) + expires_in
        query = urlencode(
            {
                "expires": expires,
                "filename": filename,
                "content_type": content_type,
                "signature": self._signature(key, expires, filename, content_type),
            }
        )
        return f"{self.public_url}{LOCAL_DOWNLOAD_PREFIX}/{key}?{query}"

    def verify(
        self, key: str, *, expires: int, filename: str, content_type: str, signature: str
    ) -> None:
        expected = self._signature(key, expires, filename, content_type)
        if not hmac.compare_digest(expected, signature) or expires < time.time():
            raise InvalidSignature()
