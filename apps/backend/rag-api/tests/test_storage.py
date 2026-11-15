"""Storage backends: same behaviour on the local disk and on S3 (Garage).

The S3 cases run against the Garage of infra/docker with the S3_* settings of
.env, and are skipped if it is not running.
"""

import io
import socket
import time
import uuid
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.core.storage import (
    LocalStorage,
    ObjectNotFound,
    S3Storage,
    content_disposition,
    document_version_key,
    local_router,
)


def garage_available() -> bool:
    if not (settings.s3_endpoint_url and settings.s3_access_key_id):
        return False
    url = urlparse(settings.s3_endpoint_url)
    try:
        with socket.create_connection((url.hostname, url.port or 80), timeout=0.5):
            return True
    except OSError:
        return False


def s3_storage() -> S3Storage:
    secret = settings.s3_secret_access_key
    return S3Storage(
        bucket=settings.s3_bucket,
        region=settings.s3_region,
        access_key_id=settings.s3_access_key_id,
        secret_access_key=secret.get_secret_value() if secret else None,
        endpoint_url=settings.s3_endpoint_url,
        force_path_style=settings.s3_force_path_style,
    )


@pytest.fixture(params=["local", "s3"])
async def storage(request, tmp_path):
    if request.param == "local":
        yield LocalStorage(tmp_path, public_url="http://rag-api", signing_key=b"k" * 32)
        return
    if not garage_available():
        pytest.skip("Garage is not running (infra/docker)")
    backend = s3_storage()
    yield backend
    async for stored in backend.list_objects("tests/"):
        await backend.delete(stored.key)


@pytest.fixture
def prefix() -> str:
    return f"tests/{uuid.uuid4()}/"


async def read_all(storage, key: str) -> bytes:
    return b"".join([chunk async for chunk in storage.open(key)])


async def test_put_open_and_delete(storage, prefix):
    key = f"{prefix}file"
    content = b"%PDF-1.7 " + b"x" * 3_000_000  # more than one read chunk
    await storage.put(key, io.BytesIO(content), content_type="application/pdf")
    assert await read_all(storage, key) == content

    await storage.delete(key)
    with pytest.raises(ObjectNotFound):
        await read_all(storage, key)
    await storage.delete(key)  # idempotent


async def test_list_objects_by_prefix(storage, prefix):
    for name in ("b", "a"):
        await storage.put(f"{prefix}{name}", io.BytesIO(b"data"), content_type="text/plain")
    await storage.put(f"{prefix}other/c", io.BytesIO(b"12345"), content_type="text/plain")

    listed = [stored async for stored in storage.list_objects(prefix)]
    assert [stored.key for stored in listed] == [f"{prefix}a", f"{prefix}b", f"{prefix}other/c"]
    assert [stored.size for stored in listed] == [4, 4, 5]
    assert all(stored.last_modified.tzinfo is not None for stored in listed)


async def test_presigned_url_downloads_with_the_original_name(storage, prefix):
    key = f"{prefix}file"
    await storage.put(key, io.BytesIO(b"hello"), content_type="text/plain")
    url = await storage.presigned_download_url(
        key, filename="Política de vacaciones.txt", content_type="text/plain", expires_in=60
    )
    if isinstance(storage, LocalStorage):
        pytest.skip("covered by test_local_download_route")
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
    assert response.status_code == 200
    assert response.content == b"hello"
    assert response.headers["content-disposition"] == content_disposition(
        "Política de vacaciones.txt"
    )


# KEYS AND NAMES


def test_document_version_key_never_contains_the_file_name():
    organization_id, document_id, version_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    assert document_version_key(organization_id, document_id, version_id) == (
        f"orgs/{organization_id}/documents/{document_id}/versions/{version_id}"
    )


def test_content_disposition_keeps_utf8_names_and_escapes_quotes():
    assert content_disposition('Informe "final" ñ.pdf') == (
        "attachment; filename=\"Informe _final_ _.pdf\"; "
        "filename*=UTF-8''Informe%20%22final%22%20%C3%B1.pdf"
    )


def test_local_keys_cannot_leave_the_root(tmp_path):
    storage = LocalStorage(tmp_path / "root", public_url="http://rag-api", signing_key=b"k")
    with pytest.raises(ValueError):
        storage.path_of("../outside")


# LOCAL SIGNED DOWNLOAD ROUTE


@pytest.fixture
def local(tmp_path, monkeypatch) -> LocalStorage:
    storage = LocalStorage(tmp_path, public_url="http://rag-api", signing_key=b"k" * 32)
    monkeypatch.setattr(local_router, "get_storage", lambda: storage)
    return storage


@pytest.fixture
async def client():
    app = FastAPI()
    app.include_router(local_router.router)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://rag-api") as c:
        yield c


async def test_local_download_route(local, client):
    await local.put("orgs/a/file", io.BytesIO(b"hello"), content_type="text/plain")
    url = await local.presigned_download_url(
        "orgs/a/file", filename="Acta ñ.txt", content_type="text/plain", expires_in=60
    )
    response = await client.get(url)
    assert response.status_code == 200
    assert response.content == b"hello"
    assert response.headers["content-disposition"] == content_disposition("Acta ñ.txt")


@pytest.mark.parametrize("tamper", ["filename", "signature", "expired"])
async def test_local_download_route_rejects_tampered_or_expired_links(local, client, tamper):
    await local.put("orgs/a/file", io.BytesIO(b"hello"), content_type="text/plain")
    url = urlparse(
        await local.presigned_download_url(
            "orgs/a/file", filename="a.txt", content_type="text/plain", expires_in=60
        )
    )
    params = {name: values[0] for name, values in parse_qs(url.query).items()}
    if tamper == "filename":
        params["filename"] = "b.txt"
    elif tamper == "signature":
        params["signature"] = "0" * 64
    else:
        params["expires"] = str(int(time.time()) - 1)
    response = await client.get(url.path, params=params)
    assert response.status_code == 403
