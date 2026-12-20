"""Storage in an S3-compatible service: Garage in development, a managed service
(AWS S3, Cloudflare R2, Google Cloud Storage with HMAC keys) in production."""

import datetime
from collections.abc import AsyncIterator
from typing import BinaryIO

import aioboto3
from botocore.config import Config
from botocore.exceptions import ClientError

from .base import READ_CHUNK_SIZE, ObjectNotFound, StoredObject, content_disposition


class S3Storage:
    def __init__(
        self,
        *,
        bucket: str,
        region: str,
        access_key_id: str | None,
        secret_access_key: str | None,
        endpoint_url: str | None = None,
        public_endpoint_url: str | None = None,
        force_path_style: bool = True,
    ):
        self.bucket = bucket
        self.endpoint_url = endpoint_url or None
        self.public_endpoint_url = public_endpoint_url or self.endpoint_url
        self.session = aioboto3.Session(
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name=region,
        )
        self.config = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path" if force_path_style else "auto"},
            # Only send/verify checksums when the operation requires them: some
            # S3-compatible services do not support the newer default checksums
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        )

    def _client(self, endpoint_url: str | None = None):
        return self.session.client(
            "s3", endpoint_url=endpoint_url or self.endpoint_url, config=self.config
        )

    async def put(self, key: str, file: BinaryIO, *, content_type: str) -> None:
        async with self._client() as s3:
            # Multipart upload for big files, handled by upload_fileobj
            await s3.upload_fileobj(
                file, self.bucket, key, ExtraArgs={"ContentType": content_type}
            )

    async def open(self, key: str) -> AsyncIterator[bytes]:
        async with self._client() as s3:
            try:
                response = await s3.get_object(Bucket=self.bucket, Key=key)
            except ClientError as exc:
                if exc.response["Error"]["Code"] in ("NoSuchKey", "404"):
                    raise ObjectNotFound(key) from exc
                raise
            body = response["Body"]
            try:
                async for chunk in body.iter_chunks(READ_CHUNK_SIZE):
                    yield chunk
            finally:
                body.close()

    async def delete(self, key: str) -> None:
        async with self._client() as s3:
            # S3 deletes are idempotent: a missing key is not an error
            await s3.delete_object(Bucket=self.bucket, Key=key)

    async def list_objects(self, prefix: str) -> AsyncIterator[StoredObject]:
        async with self._client() as s3:
            paginator = s3.get_paginator("list_objects_v2")
            async for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
                for item in page.get("Contents", []):
                    last_modified: datetime.datetime = item["LastModified"]
                    yield StoredObject(
                        key=item["Key"], size=item["Size"], last_modified=last_modified
                    )

    async def presigned_download_url(
        self, key: str, *, filename: str, content_type: str, expires_in: int
    ) -> str:
        # Presigning is local (no request); signed for the address the browser uses
        async with self._client(self.public_endpoint_url) as s3:
            return await s3.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": self.bucket,
                    "Key": key,
                    "ResponseContentDisposition": content_disposition(filename),
                    "ResponseContentType": content_type,
                },
                ExpiresIn=expires_in,
            )
