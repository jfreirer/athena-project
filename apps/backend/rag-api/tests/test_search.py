"""Semantic search: permissions, filters, order and the data of each result."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.main import app
from app.modules.indexing.embeddings import _embedder_dependency
from tests.fakes import FakeEmbedder, axis_vector, vector_with_similarity
from tests.helpers import (
    add_membership,
    add_project_member,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
    index_chunk,
    insert_returning,
)


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID  # viewer has a role
    other_project_id: uuid.UUID
    task_id: uuid.UUID
    document_id: uuid.UUID
    admin: uuid.UUID
    viewer: uuid.UUID
    member: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    other_organization_id = await create_organization(db, "Other")
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    foreign_project_id = await create_project(db, other_organization_id, "FOR")
    task_id = await create_task(db, organization_id, project_id)
    admin = await create_user(db, "admin@acme.test")
    viewer = await create_user(db, "viewer@acme.test")
    member = await create_user(db, "member@acme.test")
    await add_membership(db, admin, organization_id, "admin")
    await add_membership(db, viewer, organization_id, "contributor")
    await add_membership(db, member, organization_id, "contributor")
    await add_project_member(db, project_id, viewer, organization_id, "viewer")
    document_id = await insert_returning(
        db,
        "INSERT INTO rag.documents (organization_id, scope, title)"
        " VALUES (:organization_id, 'organization', 'Manual') RETURNING document_id",
        organization_id=organization_id,
    )
    version_id = await insert_returning(
        db,
        "INSERT INTO rag.document_versions (organization_id, document_id, version_number,"
        " storage_key, original_filename, mime_type, size_bytes, checksum_sha256)"
        " VALUES (:organization_id, :document_id, 1, 'k', 'm.pdf', 'application/pdf', 1,"
        " repeat('a', 64)) RETURNING document_version_id",
        organization_id=organization_id,
        document_id=document_id,
    )
    # Similarity with the query (axis 0): organization document 0.9, ATH task 0.8,
    # OPS project 0.95, other organization 0.99
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="document",
        document_id=document_id,
        document_version_id=version_id,
        content="Vacaciones: 23 días",
        metadata={"page": 2},
        vector=vector_with_similarity(0.9, 1),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="task",
        project_id=project_id,
        task_id=task_id,
        content="ATH-1 · tarea · Exportar",
        metadata={"key": "ATH-1", "task_type": "task"},
        vector=vector_with_similarity(0.8, 2),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="project",
        project_id=other_project_id,
        content="Proyecto OPS",
        vector=vector_with_similarity(0.95, 3),
    )
    await index_chunk(
        db,
        organization_id=other_organization_id,
        source_type="project",
        project_id=foreign_project_id,
        content="Otra organización",
        vector=vector_with_similarity(0.99, 4),
    )
    await db.commit()
    return World(
        organization_id, project_id, other_project_id, task_id, document_id, admin, viewer, member
    )


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    app.dependency_overrides[_embedder_dependency] = lambda: embedder
    yield embedder
    app.dependency_overrides.clear()


@pytest.fixture
async def api(db, embedder):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def search(api, world, user: str, **body):
    return await api.post(
        "/search",
        json={"query": "vacaciones", **body},
        headers=auth_headers(getattr(world, user), world.organization_id),
    )


async def test_the_miembro_searches_its_projects_and_the_organization_documents(api, world, db):
    # organization role contributor ("Miembro"), member of ATH
    miembro = await create_user(db, "miembro@acme.test")
    await add_membership(db, miembro, world.organization_id, "contributor")
    await add_project_member(db, world.project_id, miembro, world.organization_id, "member")
    await db.commit()
    response = await api.post(
        "/search",
        json={"query": "vacaciones"},
        headers=auth_headers(miembro, world.organization_id),
    )
    assert response.status_code == 200
    # the organization's document and the task of its project, but not the other project (OPS)
    assert [hit["content"] for hit in response.json()["results"]] == [
        "Vacaciones: 23 días",
        "ATH-1 · tarea · Exportar",
    ]


async def test_the_project_manager_searches_every_project_and_the_documents(api, world, db):
    # organization role member ("Project Manager"), without a role in any project
    manager = await create_user(db, "manager@acme.test")
    await add_membership(db, manager, world.organization_id, "member")
    await db.commit()
    response = await api.post(
        "/search",
        json={"query": "vacaciones"},
        headers=auth_headers(manager, world.organization_id),
    )
    assert response.status_code == 200
    assert [hit["content"] for hit in response.json()["results"]] == [
        "Proyecto OPS",
        "Vacaciones: 23 días",
        "ATH-1 · tarea · Exportar",
    ]


async def contents(api, world, user: str, **body) -> list[str]:
    response = await search(api, world, user, **body)
    assert response.status_code == 200, response.text
    return [result["content"] for result in response.json()["results"]]


@pytest.mark.parametrize(
    ("user", "expected"),
    [
        ("admin", ["Proyecto OPS", "Vacaciones: 23 días", "ATH-1 · tarea · Exportar"]),
        ("viewer", ["Vacaciones: 23 días", "ATH-1 · tarea · Exportar"]),
        ("member", ["Vacaciones: 23 días"]),
    ],
)
async def test_only_visible_content_most_similar_first(api, world, user, expected):
    assert await contents(api, world, user) == expected


async def test_query_is_embedded_as_a_query(api, world, embedder):
    await search(api, world, "member", query="  ¿Cuántos días?  ")
    assert embedder.queries == ["¿Cuántos días?"]


async def test_result_data(api, world):
    response = await search(api, world, "viewer")
    document, task = response.json()["results"]
    assert document["source_type"] == "document"
    assert document["document"] == {"document_id": str(world.document_id), "title": "Manual"}
    assert document["metadata"] == {"page": 2}
    assert document["project"] is None
    assert document["similarity"] == pytest.approx(0.9, abs=1e-3)
    assert task["task_key"] == "ATH-1"
    assert task["project"] == {"project_id": str(world.project_id), "key": "ATH", "name": "ATH"}


async def test_filters(api, world):
    assert await contents(api, world, "admin", source_types=["task", "project"]) == [
        "Proyecto OPS",
        "ATH-1 · tarea · Exportar",
    ]
    assert await contents(api, world, "admin", project_id=str(world.project_id)) == [
        "ATH-1 · tarea · Exportar"
    ]
    assert await contents(api, world, "admin", task_id=str(world.task_id)) == [
        "ATH-1 · tarea · Exportar"
    ]
    assert await contents(api, world, "admin", min_similarity=0.85, limit=10) == [
        "Proyecto OPS",
        "Vacaciones: 23 días",
    ]
    assert await contents(api, world, "admin", limit=1) == ["Proyecto OPS"]


async def test_project_not_visible(api, world):
    response = await search(api, world, "viewer", project_id=str(world.other_project_id))
    assert response.status_code == 404


async def test_task_of_a_project_not_visible_returns_nothing(api, world):
    assert await contents(api, world, "member", task_id=str(world.task_id)) == []


async def test_other_embedding_models_are_ignored(api, world, db):
    await db.execute(text("UPDATE rag.chunk_embeddings SET embedding_model = 'old-model@768'"))
    await db.commit()
    assert await contents(api, world, "admin") == []


async def test_provider_down(api, world, embedder):
    embedder.fail = True
    assert (await search(api, world, "admin")).status_code == 503


async def test_query_is_validated(api, world):
    assert (await search(api, world, "admin", query="   ")).status_code == 422
    assert (await search(api, world, "admin", limit=500)).status_code == 422
