"""Assistant: retrieval over the visible content and chat generation (nothing is stored)."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.llm import LLMError, _llm_dependency
from app.main import app
from app.modules.indexing.embeddings import _embedder_dependency
from tests.fakes import FakeEmbedder, FakeLLM, axis_vector, vector_with_similarity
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
    project_id: uuid.UUID
    other_project_id: uuid.UUID
    task_id: uuid.UUID
    other_task_id: uuid.UUID
    document_id: uuid.UUID
    viewer: uuid.UUID
    member: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    task_id = await create_task(db, organization_id, project_id, number=1)
    other_task_id = await create_task(db, organization_id, other_project_id, number=1)
    viewer = await create_user(db, "viewer@acme.test")
    member = await create_user(db, "member@acme.test")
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
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="document",
        document_id=document_id,
        document_version_id=version_id,
        content="Manual de vacaciones",
        vector=vector_with_similarity(0.9, 1),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="task",
        project_id=project_id,
        task_id=task_id,
        content="ATH-1 · tarea visible",
        metadata={"key": "ATH-1", "task_type": "task"},
        vector=vector_with_similarity(0.8, 2),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="task",
        project_id=other_project_id,
        task_id=other_task_id,
        content="OPS-1 · tarea oculta",
        metadata={"key": "OPS-1", "task_type": "task"},
        vector=vector_with_similarity(0.95, 3),
    )
    await db.commit()

    return World(
        organization_id=organization_id,
        project_id=project_id,
        other_project_id=other_project_id,
        task_id=task_id,
        other_task_id=other_task_id,
        document_id=document_id,
        viewer=viewer,
        member=member,
    )


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    app.dependency_overrides[_embedder_dependency] = lambda: embedder
    yield embedder
    app.dependency_overrides.clear()


@pytest.fixture
def llm() -> FakeLLM:
    llm = FakeLLM(chat_outputs=["Respuesta con fuentes [1] y [2]"])
    app.dependency_overrides[_llm_dependency] = lambda: llm
    yield llm
    app.dependency_overrides.clear()


@pytest.fixture
async def api(db, embedder, llm):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def test_the_miembro_asks_from_its_projects_and_the_organization_documents(api, world, db):
    miembro = await create_user(db, "miembro@acme.test")
    await add_membership(db, miembro, world.organization_id, "contributor")
    await add_project_member(db, world.project_id, miembro, world.organization_id, "member")
    await db.commit()
    response = await api.post(
        "/assistant/query",
        json={"query": "Hola"},
        headers=auth_headers(miembro, world.organization_id),
    )
    assert response.status_code == 200, response.text
    # the organization's "Manual" and the task of its project; never the other project's task
    assert [source["content"] for source in response.json()["sources"]] == [
        "Manual de vacaciones",
        "ATH-1 · tarea visible",
    ]


async def test_the_project_manager_asks_over_every_project_and_the_documents(api, world, db):
    manager = await create_user(db, "manager@acme.test")
    await add_membership(db, manager, world.organization_id, "member")
    await db.commit()
    response = await api.post(
        "/assistant/query",
        json={"query": "Hola"},
        headers=auth_headers(manager, world.organization_id),
    )
    assert response.status_code == 200, response.text
    contents = [source["content"] for source in response.json()["sources"]]
    # the organization's "Manual" and the tasks of every project, with or without a role
    assert "Manual de vacaciones" in contents
    assert "ATH-1 · tarea visible" in contents
    assert len(contents) > 2


async def test_query_answers_without_storing_anything(api, world, llm):
    llm.chat_outputs[:] = ["Vacaciones", "Respuesta con fuentes [1] y [2]"]
    headers = auth_headers(world.viewer, world.organization_id)
    response = await api.post(
        "/assistant/query",
        json={
            "query": "Y las vacaciones?",
            "history": [
                {"role": "user", "content": "Hola"},
                {"role": "assistant", "content": "Hola, dime."},
            ],
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["content"] == "Respuesta con fuentes [1] y [2]"
    assert [source["content"] for source in data["sources"]] == [
        "Manual de vacaciones",
        "ATH-1 · tarea visible",
    ]

    # The caller's history reaches the model, followed by the question with its context.
    sent = llm.chat_calls[1]["messages"]
    assert [message.content for message in sent[:2]] == ["Hola", "Hola, dime."]
    assert "Contexto recuperado" in sent[-1].content

    # Nothing is stored: the old conversation endpoints and tables are gone.
    assert (await api.get("/assistant/conversations", headers=headers)).status_code == 404


async def test_a_code_in_the_question_brings_its_chunk_even_if_it_does_not_look_alike(
    api, world, db, llm
):
    llm.chat_outputs.append("Otra respuesta")
    task_id = await create_task(db, world.organization_id, world.project_id, number=7)
    await index_chunk(
        db,
        organization_id=world.organization_id,
        source_type="task",
        project_id=world.project_id,
        task_id=task_id,
        content="ATH-7 · bug · Pagos\n\nFalla con ERR_4012",
        metadata={"key": "ATH-7", "task_type": "bug"},
        vector=vector_with_similarity(0.2, 9),
    )
    await db.commit()
    headers = auth_headers(world.viewer, world.organization_id)

    asked = await api.post(
        "/assistant/query", json={"query": "¿Qué pasa con ATH-7?"}, headers=headers
    )
    assert asked.status_code == 200, asked.text
    contents = [source["content"] for source in asked.json()["sources"]]
    assert contents[0].startswith("ATH-7 · bug")

    # Without a code, a chunk below the minimum similarity is not used
    other = await api.post(
        "/assistant/query", json={"query": "¿Qué pasa con Pagos?"}, headers=headers
    )
    assert not any(source["content"].startswith("ATH-7") for source in other.json()["sources"])


async def test_assistant_tables_are_dropped(db):
    leftovers = (
        await db.execute(
            text(
                "SELECT table_name FROM information_schema.tables"
                " WHERE table_schema = 'rag' AND table_name LIKE 'assistant_%'"
            )
        )
    ).scalars().all()
    assert leftovers == []


async def test_query_scope_and_errors(api, world, embedder, llm):
    headers = auth_headers(world.viewer, world.organization_id)

    hidden = await api.post(
        "/assistant/query",
        json={"query": "Que hay?", "project_id": str(world.other_project_id)},
        headers=headers,
    )
    assert hidden.status_code == 404

    embedder.fail = True
    unavailable = await api.post("/assistant/query", json={"query": "Hola"}, headers=headers)
    assert unavailable.status_code == 503

    embedder.fail = False
    llm.chat_outputs[:] = [LLMError("down")]
    unavailable = await api.post("/assistant/query", json={"query": "Hola"}, headers=headers)
    assert unavailable.status_code == 503


async def test_query_keeps_only_the_latest_history(api, world, llm):
    llm.chat_outputs[:] = ["Hola", "Respuesta"]
    history = [
        {"role": "user" if index % 2 == 0 else "assistant", "content": f"turno {index}"}
        for index in range(settings.assistant_history_messages + 4)
    ]
    response = await api.post(
        "/assistant/query",
        json={"query": "Hola", "history": history},
        headers=auth_headers(world.viewer, world.organization_id),
    )
    assert response.status_code == 200, response.text

    sent = llm.chat_calls[1]["messages"]
    assert len(sent) == settings.assistant_history_messages + 1
    assert sent[0].content == "turno 4"


async def test_follow_up_is_searched_as_a_standalone_question(api, world, embedder, llm):
    llm.chat_outputs[:] = ["¿Qué dice el manual de vacaciones?", "Respuesta"]
    response = await api.post(
        "/assistant/query",
        json={
            "query": "¿y esa?",
            "history": [
                {"role": "user", "content": "¿Qué dice el manual de vacaciones?"},
                {"role": "assistant", "content": "Trata de las vacaciones."},
            ],
        },
        headers=auth_headers(world.viewer, world.organization_id),
    )
    assert response.status_code == 200, response.text

    assert embedder.queries == ["¿Qué dice el manual de vacaciones?"]
    assert llm.chat_calls[0]["system"].startswith("Reescribe")
    assert llm.chat_calls[0]["messages"][-1].content == "Pregunta: ¿y esa?"
    assert "Pregunta del usuario:\n¿y esa?" in llm.chat_calls[1]["messages"][-1].content


async def test_a_failed_rewrite_searches_with_the_question_as_written(api, world, embedder, llm):
    llm.chat_outputs[:] = [LLMError("down"), "Respuesta"]
    response = await api.post(
        "/assistant/query",
        json={
            "query": "¿y esa?",
            "history": [{"role": "user", "content": "Hola"}],
        },
        headers=auth_headers(world.viewer, world.organization_id),
    )
    assert response.status_code == 200, response.text
    assert embedder.queries == ["¿y esa?"]


async def test_a_code_of_the_question_survives_the_rewrite(api, world, embedder, llm):
    llm.chat_outputs[:] = ["¿Qué pasó con el bug?", "Respuesta"]
    await api.post(
        "/assistant/query",
        json={
            "query": "¿y ATH-1?",
            "history": [{"role": "user", "content": "Hablemos de bugs"}],
        },
        headers=auth_headers(world.viewer, world.organization_id),
    )
    assert embedder.queries == ["¿Qué pasó con el bug? ATH-1"]


async def test_without_history_the_question_is_not_rewritten(api, world, embedder, llm):
    llm.chat_outputs[:] = ["Respuesta"]
    await api.post(
        "/assistant/query",
        json={"query": "Hola"},
        headers=auth_headers(world.viewer, world.organization_id),
    )
    assert len(llm.chat_calls) == 1
    assert embedder.queries == ["Hola"]
