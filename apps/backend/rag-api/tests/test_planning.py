"""Planning of a new project: drafts, permissions, generation and applying."""

import datetime
import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.config import settings
from app.core.llm import LLMError
from app.main import app
from app.modules.planning import generation
from app.modules.planning.models import ProjectPlanDraft
from app.modules.planning.service import delete_expired_drafts
from tests.fakes import (
    FakeEffort,
    FakeEmbedder,
    FakeLLM,
    FakeStructure,
    axis_vector,
    vector_with_similarity,
)
from tests.helpers import (
    add_membership,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
    index_chunk,
)

WORKER = "test-worker"
DESCRIPTION = "Portal para que los clientes descarguen sus facturas y gestionen sus datos."


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    similar_project: uuid.UUID  # ATH
    other_project: uuid.UUID  # OPS, not similar
    done_task: uuid.UUID  # ATH-1, finished with 9h
    admin: uuid.UUID
    other_admin: uuid.UUID
    member: uuid.UUID
    outsider: uuid.UUID  # no membership in the organization


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    similar = await create_project(db, organization_id, "ATH")
    other = await create_project(db, organization_id, "OPS")
    task = await create_task(db, organization_id, similar, number=1)
    users = {
        name: await create_user(db, f"{name}@acme.test")
        for name in ("admin", "other_admin", "member", "outsider")
    }
    await add_membership(db, users["admin"], organization_id, "admin")
    await add_membership(db, users["other_admin"], organization_id, "admin")
    await add_membership(db, users["member"], organization_id, "member")
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="project",
        project_id=similar,
        content="Proyecto ATH · Portal",
        vector=vector_with_similarity(0.8, 1),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="task",
        project_id=similar,
        task_id=task,
        content="ATH-1 · tarea · Descargar facturas",
        metadata={"key": "ATH-1", "task_type": "task"},
        vector=vector_with_similarity(0.9, 2),
    )
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="project",
        project_id=other,
        content="Proyecto OPS · Infraestructura",
        vector=vector_with_similarity(0.3, 3),
    )
    await db.commit()
    return World(organization_id, similar, other, task, **users)


@pytest.fixture
def structure(world) -> FakeStructure:
    item = {
        "task_id": str(world.done_task),
        "key": "ATH-1",
        "type": "task",
        "title": "Descargar facturas",
        "description": "PDF desde el área privada",
        "status_category": "done",
        "estimate_minutes": 360,
        "actual_minutes": 540,
    }
    return FakeStructure(
        [
            {
                "project_id": str(world.similar_project),
                "key": "ATH",
                "name": "Portal",
                "description": "Portal de clientes",
                "task_count": 1,
                "estimate_minutes": 360,
                "actual_minutes": 540,
                "epics": [
                    {
                        **item,
                        "key": "ATH-2",
                        "type": "epic",
                        "title": "Facturación",
                        "tasks": [item],
                    }
                ],
                "tasks_without_epic": [],
            }
        ]
    )


@pytest.fixture
def effort(world) -> FakeEffort:
    return FakeEffort(
        [
            {
                "task_id": world.done_task,
                "project_id": world.similar_project,
                "project_key": "ATH",
                "project_name": "Portal",
                "key": "ATH-1",
                "type": "task",
                "title": "Descargar facturas",
                "status_category": "done",
                "estimate_minutes": 360,
                "actual_minutes": 540,
            }
        ]
    )


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    return embedder


@pytest.fixture
async def api(db):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def create_draft(api, world, user="admin", **body):
    return await api.post(
        "/project-plan-drafts",
        json={"key": "NEW", "name": "Portal 2", "description": DESCRIPTION, **body},
        headers=auth_headers(getattr(world, user), world.organization_id),
    )


PLAN = {
    "epics": [
        {
            "title": "Facturación",
            "description": "Facturas del cliente",
            "rationale": "Como en ATH",
            "reference_keys": ["ATH-2", "XYZ-1"],
            "tasks": [
                {"title": "Descargar facturas", "description": "PDF", "reference_keys": ["ATH-1"]},
                {"title": "  ", "description": "", "reference_keys": []},
            ],
        },
        {"title": "Perfil", "description": "", "rationale": "", "reference_keys": [], "tasks": []},
    ]
}


async def run(db, embedder, llm, structure, effort) -> None:
    for draft in await generation.queue.claim(db, worker=WORKER, limit=5):
        await generation.generate(db, embedder, llm, structure, effort, draft)


async def stored(db) -> ProjectPlanDraft:
    return (await db.execute(select(ProjectPlanDraft))).scalar_one()


# DRAFTS


async def test_create_draft(api, world, db):
    response = await create_draft(api, world)
    assert response.status_code == 202, response.text
    body = response.json()
    assert (body["status"], body["key"], body["proposal"]) == ("pending", "NEW", None)
    assert sorted((await stored(db)).allowed_project_ids) == sorted(
        [world.similar_project, world.other_project]
    )


async def test_a_project_manager_can_ask_for_a_plan(api, world, db):
    response = await create_draft(api, world, user="member")
    assert response.status_code == 202, response.text
    # it only plans from what it can see: the projects it belongs to, not every project
    allowed = set((await stored(db)).allowed_project_ids)
    assert allowed <= {world.similar_project, world.other_project}


async def test_only_organization_members_can_ask_for_a_plan(api, world):
    assert (await create_draft(api, world, user="outsider")).status_code == 403


async def test_description_must_say_something(api, world):
    assert (await create_draft(api, world, description="Un portal")).status_code == 422


async def test_drafts_are_private(api, world):
    draft = (await create_draft(api, world)).json()
    response = await api.get(
        f"/project-plan-drafts/{draft['project_plan_draft_id']}",
        headers=auth_headers(world.other_admin, world.organization_id),
    )
    assert response.status_code == 404


async def test_drafts_per_hour_are_limited(api, world, monkeypatch):
    monkeypatch.setattr(settings, "plan_max_drafts_per_hour", 1)
    assert (await create_draft(api, world)).status_code == 202
    assert (await create_draft(api, world)).status_code == 429


# GENERATION


async def test_planning_from_similar_projects(
    api, world, db, embedder, structure, effort, monkeypatch
):
    monkeypatch.setattr(settings, "estimate_min_references", 1)
    await create_draft(api, world)
    llm = FakeLLM(PLAN)
    await run(db, embedder, llm, structure, effort)

    draft = await stored(db)
    assert draft.status == "ready", draft.last_error
    # OPS is not similar enough
    assert [reference["key"] for reference in draft.references] == ["ATH"]
    assert structure.calls == [[world.similar_project]]
    [epic, empty] = draft.proposal["epics"]
    # Unknown citations dropped, empty tasks dropped
    assert epic["reference_keys"] == ["ATH-2"]
    assert [task["title"] for task in epic["tasks"]] == ["Descargar facturas"]
    estimate = epic["tasks"][0]["estimate"]
    assert estimate["suggested_minutes"] == 540
    assert estimate["references"][0]["key"] == "ATH-1"
    assert empty["tasks"] == []
    prompt = llm.calls[0]["prompt"]
    assert "ATH-1 [hecha] Descargar facturas (estimado 6h, real 9h)" in prompt
    assert "<datos>" in prompt and DESCRIPTION in prompt
    assert (draft.input_tokens, draft.prompt_version) == (100, "project-plan-v1")


async def test_planning_without_similar_projects(api, world, db, embedder, structure, effort):
    embedder.query_vector = axis_vector(10)  # similar to nothing
    await create_draft(api, world)
    llm = FakeLLM(PLAN)
    await run(db, embedder, llm, structure, effort)
    draft = await stored(db)
    assert (draft.status, draft.references) == ("ready", [])
    assert "No hay proyectos parecidos" in llm.calls[0]["prompt"]
    # No references in the context: every citation is dropped
    assert draft.proposal["epics"][0]["reference_keys"] == []


async def test_invalid_plan_is_retried_then_fails(api, world, db, embedder, structure, effort):
    await create_draft(api, world)
    empty = {
        "epics": [
            {"title": "E", "description": "", "rationale": "", "reference_keys": [], "tasks": []}
        ]
    }
    llm = FakeLLM(empty, empty)
    await run(db, embedder, llm, structure, effort)
    assert len(llm.calls) == 2
    assert (await stored(db)).status == "failed"


async def test_provider_errors_are_retried_later(api, world, db, embedder, structure, effort):
    await create_draft(api, world)
    await run(db, embedder, FakeLLM(LLMError("503")), structure, effort)
    draft = await stored(db)
    assert (draft.status, draft.attempts) == ("pending", 1)


async def test_discarded_while_generating_stays_discarded(
    api, world, db, embedder, structure, effort
):
    created = (await create_draft(api, world)).json()
    [draft] = await generation.queue.claim(db, worker=WORKER, limit=1)
    response = await api.post(
        f"/project-plan-drafts/{created['project_plan_draft_id']}/discard",
        headers=auth_headers(world.admin, world.organization_id),
    )
    assert response.status_code == 200
    await generation.generate(db, embedder, FakeLLM(PLAN), structure, effort, draft)
    assert (await stored(db)).status == "discarded"


# APPLYING


async def ready_draft(api, world, db, embedder, structure, effort) -> str:
    created = (await create_draft(api, world)).json()
    await run(db, embedder, FakeLLM(PLAN), structure, effort)
    return created["project_plan_draft_id"]


async def test_mark_as_applied(api, world, db, embedder, structure, effort):
    draft_id = await ready_draft(api, world, db, embedder, structure, effort)
    new_project = await create_project(db, world.organization_id, "NEW")
    await db.commit()
    url = f"/project-plan-drafts/{draft_id}/applied"
    headers = auth_headers(world.admin, world.organization_id)
    plan = {"epics": [{"title": "Facturación", "tasks": []}]}

    missing = await api.post(
        url, json={"project_id": str(uuid.uuid4()), "applied_plan": plan}, headers=headers
    )
    assert missing.status_code == 404
    response = await api.post(
        url, json={"project_id": str(new_project), "applied_plan": plan}, headers=headers
    )
    assert response.status_code == 200
    assert (response.json()["status"], response.json()["project_id"]) == (
        "applied",
        str(new_project),
    )
    # Applied drafts cannot be discarded nor applied again
    again = await api.post(
        url, json={"project_id": str(new_project), "applied_plan": plan}, headers=headers
    )
    assert again.status_code == 409
    discard = await api.post(f"/project-plan-drafts/{draft_id}/discard", headers=headers)
    assert discard.status_code == 409

    # Deleting the project keeps the draft
    await db.execute(text("DELETE FROM core.projects WHERE project_id = :id"), {"id": new_project})
    await db.commit()
    draft = await stored(db)
    await db.refresh(draft)
    assert (draft.status, draft.project_id) == ("applied", None)


async def test_project_of_another_organization_cannot_be_applied(
    api, world, db, embedder, structure, effort
):
    draft_id = await ready_draft(api, world, db, embedder, structure, effort)
    foreign = await create_project(db, await create_organization(db, "Other"), "FOR")
    await db.commit()
    response = await api.post(
        f"/project-plan-drafts/{draft_id}/applied",
        json={"project_id": str(foreign), "applied_plan": {}},
        headers=auth_headers(world.admin, world.organization_id),
    )
    assert response.status_code == 404


async def test_expired_drafts_are_deleted(api, world, db):
    await create_draft(api, world)
    assert await delete_expired_drafts(db) == 0
    await db.execute(
        text("UPDATE rag.project_plan_drafts SET created_at = :old"),
        {"old": datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=60)},
    )
    await db.commit()
    assert await delete_expired_drafts(db) == 1


async def test_open_drafts_of_the_user(api, world, db):
    first = (await create_draft(api, world)).json()
    second = (await create_draft(api, world, key="TWO")).json()
    await create_draft(api, world, user="other_admin")
    headers = auth_headers(world.admin, world.organization_id)
    await api.post(f"/project-plan-drafts/{first['project_plan_draft_id']}/discard", headers=headers)

    response = await api.get("/project-plan-drafts", headers=headers)
    assert response.status_code == 200
    assert [draft["project_plan_draft_id"] for draft in response.json()] == [
        second["project_plan_draft_id"]
    ]
    # a Project Manager only lists its own drafts: none of the admins'
    member = await api.get(
        "/project-plan-drafts", headers=auth_headers(world.member, world.organization_id)
    )
    assert (member.status_code, member.json()) == (200, [])
    outsider = await api.get(
        "/project-plan-drafts", headers=auth_headers(world.outsider, world.organization_id)
    )
    assert outsider.status_code == 403
