"""Object storage of the document files. Use ``get_storage()`` (or the ``Storage``
dependency); never build a backend by hand outside tests."""

import hashlib
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from app.core.config import settings

from .base import (
    ObjectNotFound,
    StorageBackend,
    StoredObject,
    content_disposition,
    document_version_key,
)
from .local import LocalStorage
from .s3 import S3Storage

__all__ = [
    "LocalStorage",
    "ObjectNotFound",
    "S3Storage",
    "Storage",
    "StorageBackend",
    "StoredObject",
    "content_disposition",
    "document_version_key",
    "get_storage",
]


@lru_cache
def get_storage() -> StorageBackend:
    if settings.storage_backend == "s3":
        secret = settings.s3_secret_access_key
        return S3Storage(
            bucket=settings.s3_bucket,
            region=settings.s3_region,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=secret.get_secret_value() if secret else None,
            endpoint_url=settings.s3_endpoint_url,
            public_endpoint_url=settings.s3_public_endpoint_url,
            force_path_style=settings.s3_force_path_style,
        )
    # Download links signed with a key derived from the JWT secret (never the secret itself)
    signing_key = hashlib.sha256(
        b"rag-api local storage:" + settings.jwt_secret_key.get_secret_value().encode()
    ).digest()
    return LocalStorage(
        settings.storage_local_path,
        public_url=settings.rag_api_public_url,
        signing_key=signing_key,
    )


Storage = Annotated[StorageBackend, Depends(get_storage)]
