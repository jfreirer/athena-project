"""General settings (Google API key, automatic indexing): permissions, secrecy of the key and
the effect on the services that use them."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import text

from app.core import runtime_settings, secrets
from app.core.config import settings
from app.core.llm import GeminiLLM, LLMError
from app.core.storage import LocalStorage, get_storage
from app.main import app
from app.modules.indexing.embeddings import EmbeddingError, GeminiEmbedder
from app.worker import Worker
from tests.fakes import FakeEmbedder, pdf_with_pages
from tests.helpers import (
    add_membership,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
)

KEY = "AIzaSyA-test-key-1234567890abcdefgh"


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    superadmin: uuid.UUID
    admin: uuid.UUID
    member: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    superadmin = await create_user(db, "root@athena.test")
    await db.execute(
        text("UPDATE core.users SET is_superadmin = true WHERE user_id = :id"), {"id": superadmin}
    )
    admin = await create_user(db, "ana@acme.test")
    member = await create_user(db, "mario@acme.test")
    await add_membership(db, admin, organization_id, "admin")
    await add_membership(db, member, organization_id, "member")
    project_id = await create_project(db, organization_id, "ATH")
    await create_task(db, organization_id, project_id)
    await db.commit()
    return World(organization_id, superadmin, admin, member)


@pytest.fixture
def storage(tmp_path) -> LocalStorage:
    storage = LocalStorage(tmp_path, public_url="http://test", signing_key=b"k" * 32)
    app.dependency_overrides[get_storage] = lambda: storage
    yield storage
    app.dependency_overrides.clear()


@pytest.fixture
async def api(db, storage, monkeypatch):
    # No key in the environment unless a test sets one
    monkeypatch.setattr(settings, "google_api_key", None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


def root(world: World) -> dict[str, str]:
    # Platform settings need no organization
    return auth_headers(world.superadmin)


async def save(api, world, **body):
    return await api.put("/settings", json=body, headers=root(world))


async def read(api, world) -> dict:
    response = await api.get("/settings", headers=root(world))
    assert response.status_code == 200, response.text
    return response.json()


# PERMISSIONS


async def test_only_the_superadmin_can_use_it(api, world):
    for user in (world.admin, world.member):
        headers = auth_headers(user, world.organization_id)
        assert (await api.get("/settings", headers=headers)).status_code == 403
        assert (
            await api.put("/settings", json={"auto_indexing": True}, headers=headers)
        ).status_code == 403
    assert (await api.get("/settings")).status_code == 401


# READ AND WRITE


async def test_defaults(api, world):
    assert await read(api, world) == {
        "google_api_key": {"configured": False, "source": None, "hint": None},
        "auto_indexing": False,
        "updated_at": None,
        "updated_by": None,
    }


async def test_the_key_is_stored_encrypted_and_never_returned(api, db, world):
    response = await save(api, world, google_api_key=f"  {KEY}  ")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["google_api_key"] == {"configured": True, "source": "database", "hint": "…efgh"}
    assert data["updated_by"] == "root@athena.test"
    assert KEY not in response.text and KEY not in (await api.get("/settings", headers=root(world))).text

    stored = (await db.execute(text("SELECT google_api_key_encrypted FROM rag.app_settings"))).scalar_one()
    assert KEY not in stored
    assert secrets.decrypt(stored) == KEY
    assert runtime_settings.google_api_key() == KEY


async def test_partial_updates_keep_the_rest(api, world):
    await save(api, world, google_api_key=KEY)
    after_flag = (await save(api, world, auto_indexing=True)).json()
    assert after_flag["auto_indexing"] is True
    assert after_flag["google_api_key"]["configured"] is True

    after_key = (await save(api, world, google_api_key="AIzaSyB-other-key-0987654321zyxwv")).json()
    assert after_key["auto_indexing"] is True
    assert after_key["google_api_key"]["hint"] == "…yxwv"


async def test_removing_the_key_falls_back_to_the_environment(api, world, monkeypatch):
    await save(api, world, google_api_key=KEY)
    monkeypatch.setattr(settings, "google_api_key", SecretStr("env-key-0123456789"))
    assert (await read(api, world))["google_api_key"]["source"] == "database"

    removed = (await api.put("/settings", json={"google_api_key": None}, headers=root(world))).json()
    assert removed["google_api_key"] == {"configured": True, "source": "environment", "hint": "…6789"}
    assert runtime_settings.google_api_key() == "env-key-0123456789"


async def test_the_key_is_validated(api, world):
    for bad in ("", "short", "x" * 300):
        assert (await save(api, world, google_api_key=bad)).status_code == 422


async def test_an_unreadable_key_counts_as_not_configured(api, db, world, monkeypatch):
    await save(api, world, google_api_key=KEY)
    # The shared secret changed: what was stored cannot be decrypted any more
    monkeypatch.setattr(settings, "jwt_secret_key", SecretStr("x" * 40))
    data = await read(api, world)
    assert data["google_api_key"]["configured"] is False


# EFFECT ON THE SERVICES


async def test_models_use_the_stored_key_and_follow_changes(api, world, monkeypatch):
    llm, embedder = GeminiLLM(), GeminiEmbedder()
    with pytest.raises(LLMError):
        llm.client
    with pytest.raises(EmbeddingError):
        embedder.client

    await save(api, world, google_api_key=KEY)
    assert llm.client._api_client.api_key == KEY
    first = embedder.client
    assert embedder.client is first

    other = "AIzaSyB-other-key-0987654321zyxwv"
    await save(api, world, google_api_key=other)
    assert llm.client._api_client.api_key == other
    assert embedder.client is not first


async def test_documents_wait_for_an_admin_unless_automatic_indexing_is_on(api, db, world):
    async def upload() -> dict:
        response = await api.post(
            "/documents",
            data={"scope": "organization"},
            files={"file": ("a.pdf", pdf_with_pages("Hola"), "application/pdf")},
            headers=auth_headers(world.admin, world.organization_id),
        )
        assert response.status_code == 201, response.text
        return response.json()["current_version"]

    assert (await upload())["status"] == "not_indexed"
    assert await db.scalar(text("SELECT count(*) FROM rag.ingestion_jobs")) == 0

    await save(api, world, auto_indexing=True)
    assert (await upload())["status"] == "pending"
    assert await db.scalar(text("SELECT count(*) FROM rag.ingestion_jobs")) == 1


async def test_the_worker_polls_core_only_with_automatic_indexing(api, db, world, storage):
    worker = Worker(storage, FakeEmbedder())

    await worker.run_once()
    assert await db.scalar(text("SELECT count(*) FROM rag.chunks")) == 0
    assert await db.scalar(text("SELECT count(*) FROM rag.ingestion_jobs")) == 0

    await save(api, world, auto_indexing=True)
    worker.next_sync = 0.0
    while await worker.run_once():
        pass
    assert await db.scalar(text("SELECT count(*) FROM rag.chunks")) >= 2

    # Turned off again: a change in core is not polled, and what an admin queued is processed
    await save(api, world, auto_indexing=False)
    await db.execute(text("UPDATE core.tasks SET title = 'Cambiado', updated_at = now()"))
    await db.commit()
    worker.next_sync = 0.0
    await worker.run_once()
    assert await db.scalar(text("SELECT count(*) FROM rag.ingestion_jobs WHERE status = 'pending'")) == 0
