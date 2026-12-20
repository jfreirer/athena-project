"""Bug resolution proposals: requests, cache, limits, generation and ratings."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.config import settings
from app.core.llm import LLMError, LLMInvalidOutput
from app.main import app
from app.modules.bug_resolution import queue
from app.modules.bug_resolution.bugs import get_bug_source
from app.modules.bug_resolution.generation import generate, symptoms_text
from app.modules.bug_resolution.models import BugResolutionSuggestion
from app.worker import Worker
from tests.fakes import (
    FakeBugs,
    FakeEmbedder,
    FakeLLM,
    axis_vector,
    vector_with_similarity,
)
from tests.helpers import (
    add_membership,
    add_project_member,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
    index_chunk,
)

WORKER = "test-worker"


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID
    other_project_id: uuid.UUID  # contributor has no role
    open_bug: uuid.UUID
    references: dict[str, uuid.UUID]
    contributor: uuid.UUID
    viewer: uuid.UUID
    member: uuid.UUID


# name -> (project, number, similarity, resolution data)
REFERENCES = {
    "cache": (
        "ATH",
        2,
        0.90,
        {"resolution": "fixed", "root_cause": "Caché", "resolution_summary": "Invalidar"},
    ),
    "cookies": (
        "ATH",
        3,
        0.80,
        {"resolution": None, "root_cause": None, "resolution_summary": None},
    ),
    "far": ("ATH", 4, 0.40, {"resolution": "fixed", "root_cause": "x", "resolution_summary": "y"}),
    "hidden": (
        "OPS",
        1,
        0.99,
        {"resolution": "fixed", "root_cause": "z", "resolution_summary": "w"},
    ),
}


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    users = {
        name: await create_user(db, f"{name}@acme.test")
        for name in ("contributor", "viewer", "member")
    }
    for user in users.values():
        await add_membership(db, user, organization_id, "contributor")
    await add_project_member(db, project_id, users["contributor"], organization_id, "member")
    await add_project_member(db, project_id, users["viewer"], organization_id, "viewer")

    open_bug = await create_task(db, organization_id, project_id, number=1)
    # The open bug itself is indexed too, and must never be its own reference
    await index_chunk(
        db,
        organization_id=organization_id,
        source_type="task",
        project_id=project_id,
        task_id=open_bug,
        content="ATH-1 · bug · Login en blanco",
        metadata={"key": "ATH-1", "task_type": "bug"},
        vector=axis_vector(0),
    )
    references = {}
    for axis, (name, (project, number, similarity, _)) in enumerate(REFERENCES.items(), start=1):
        reference_project = project_id if project == "ATH" else other_project_id
        task_id = await create_task(
            db, organization_id, reference_project, number=number + 10 * axis
        )
        references[name] = task_id
        await index_chunk(
            db,
            organization_id=organization_id,
            source_type="task",
            project_id=reference_project,
            task_id=task_id,
            content=f"{project}-{number} · bug · {name}",
            metadata={"key": f"{project}-{number}", "task_type": "bug"},
            vector=vector_with_similarity(similarity, axis),
        )
    await db.execute(text("UPDATE core.tasks SET type = 'bug'"))
    await db.commit()
    return World(organization_id, project_id, other_project_id, open_bug, references, **users)


@pytest.fixture
def bugs(world) -> FakeBugs:
    bugs = FakeBugs()
    bugs.snapshots[1] = {
        "task_id": str(world.open_bug),
        "key": "ATH-1",
        "type": "bug",
        "status_category": "todo",
        "title": "Login en blanco",
        "description": "Tras el redirect",
        "severity": "major",
        "steps_to_reproduce": "1. Entrar",
        "environment": "Safari",
        "affected_version": None,
        "comments": [
            {"author": "Ana", "body": "Solo en Safari", "created_at": "2026-10-01T10:00:00Z"}
        ],
    }
    bugs.snapshots[2] = {**bugs.snapshots[1], "type": "task"}
    bugs.snapshots[3] = {**bugs.snapshots[1], "status_category": "done"}
    for name, (project, number, _, resolution) in REFERENCES.items():
        bugs.resolved.append(
            {
                "task_id": str(world.references[name]),
                "project_id": str(world.project_id if project == "ATH" else world.other_project_id),
                "project_name": project,
                "key": f"{project}-{number}",
                "title": name,
                "description": None,
                "steps_to_reproduce": None,
                "environment": None,
                "fixed_in_version": None,
                "closed_at": "2026-09-01T10:00:00Z",
                "subtasks": [],
                "comments": [],
                **resolution,
            }
        )
    return bugs


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    return embedder


@pytest.fixture
async def api(db, bugs):
    app.dependency_overrides[get_bug_source] = lambda: bugs
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def url(world: World, number: int = 1, suffix: str = "") -> str:
    return f"/projects/{world.project_id}/tasks/{number}/resolution-suggestions{suffix}"


async def request(api, world, user="contributor", number=1, **body):
    return await api.post(
        url(world, number),
        json=body or None,
        headers=auth_headers(getattr(world, user), world.organization_id),
    )


def proposal(*keys: str, confidence: str = "high", title: str = "Invalidar la caché") -> dict:
    return {
        "title": title,
        "probable_cause": "La caché no se invalida",
        "steps": ["Invalidar al guardar", "  "],
        "confidence": confidence,
        "reference_keys": list(keys),
    }


async def run(db, embedder, llm, bugs) -> None:
    for suggestion in await queue.claim(db, worker=WORKER, limit=5):
        await generate(db, embedder, llm, bugs, suggestion)


async def stored(db) -> BugResolutionSuggestion:
    return (await db.execute(select(BugResolutionSuggestion))).scalar_one()


# REQUESTS


async def test_request_is_queued(api, world, db):
    response = await request(api, world)
    assert response.status_code == 202, response.text
    body = response.json()
    assert (body["status"], body["proposals"], body["requested_by"]["email"]) == (
        "pending",
        [],
        "contributor@acme.test",
    )
    suggestion = await stored(db)
    assert suggestion.task_id == world.open_bug
    # Only the projects of the contributor
    assert suggestion.allowed_project_ids == [world.project_id]
    assert suggestion.input_snapshot["comments"][0]["body"] == "Solo en Safari"


@pytest.mark.parametrize(("number", "expected"), [(2, 409), (3, 409), (9, 404)])
async def test_only_unresolved_bugs(api, world, number, expected):
    assert (await request(api, world, number=number)).status_code == expected


@pytest.mark.parametrize(("user", "expected"), [("viewer", 403), ("member", 404)])
async def test_request_permissions(api, world, user, expected):
    assert (await request(api, world, user=user)).status_code == expected


async def test_unchanged_bug_returns_the_last_suggestion(api, world, bugs):
    first = (await request(api, world)).json()
    again = await request(api, world)
    assert again.status_code == 200
    assert again.json()["bug_resolution_suggestion_id"] == first["bug_resolution_suggestion_id"]
    # Forced, or after the bug changes: a new one
    forced = await request(api, world, force=True)
    assert forced.status_code == 202
    bugs.snapshots[1] = {**bugs.snapshots[1], "environment": "Firefox"}
    assert (await request(api, world)).status_code == 202


async def test_requests_per_hour_are_limited(api, world, monkeypatch):
    monkeypatch.setattr(settings, "bug_suggestion_max_per_hour", 1)
    assert (await request(api, world)).status_code == 202
    assert (await request(api, world, force=True)).status_code == 429


async def test_domain_api_down(api, world, bugs):
    bugs.fail = True
    assert (await request(api, world)).status_code == 503


# GENERATION


async def test_proposals_from_similar_resolved_bugs(api, world, db, embedder, bugs):
    await request(api, world)
    llm = FakeLLM(
        {
            "proposals": [
                proposal("ATH-3", confidence="low", title="Borrar cookies"),
                proposal("ATH-2", "ATH-99"),  # ATH-99 is not a reference
                proposal("OPS-1", title="Sin referencias válidas"),
            ]
        }
    )
    await run(db, embedder, llm, bugs)

    suggestion = await stored(db)
    assert suggestion.status == "ready"
    # Not the open bug itself, not the dissimilar one, not the one of another project
    assert [bug["key"] for bug in suggestion.similar_bugs] == ["ATH-2", "ATH-3"]
    assert [p["title"] for p in suggestion.proposals] == ["Invalidar la caché", "Borrar cookies"]
    assert suggestion.proposals[0]["reference_keys"] == ["ATH-2"]
    assert suggestion.proposals[0]["steps"] == ["Invalidar al guardar"]
    assert (suggestion.input_tokens, suggestion.prompt_version) == (100, "bug-resolution-v1")
    assert embedder.queries == [symptoms_text(bugs.snapshots[1])]
    # The OPS bug was never even asked to domain-api
    assert str(world.references["hidden"]) not in [
        str(task_id) for call in bugs.context_calls for task_id in call["task_ids"]
    ]
    prompt = llm.calls[0]["prompt"]
    assert "<datos>" in prompt and "Solo en Safari" in prompt and '"Invalidar"' in prompt


async def test_without_references_the_llm_is_not_called(api, world, db, embedder, bugs):
    await request(api, world)
    bugs.resolved = []
    llm = FakeLLM()
    await run(db, embedder, llm, bugs)
    assert (await stored(db)).status == "no_references"
    assert llm.calls == []


async def test_invalid_answers_are_retried_once(api, world, db, embedder, bugs):
    await request(api, world)
    llm = FakeLLM({"proposals": [proposal("ATH-99")]}, LLMInvalidOutput("bad json"))
    await run(db, embedder, llm, bugs)
    suggestion = await stored(db)
    assert len(llm.calls) == 2
    assert "no era válida" in llm.calls[1]["prompt"]
    # Failed, but the similar bugs are kept to show them
    assert suggestion.status == "failed"
    assert [bug["key"] for bug in suggestion.similar_bugs] == ["ATH-2", "ATH-3"]


async def test_provider_errors_are_retried_later(api, world, db, embedder, bugs):
    await request(api, world)
    await run(db, embedder, FakeLLM(LLMError("429")), bugs)
    suggestion = await stored(db)
    assert (suggestion.status, suggestion.attempts) == ("pending", 1)
    assert "429" in suggestion.last_error


async def test_worker_generates_suggestions(api, world, db, embedder, bugs, tmp_path):
    from app.core.storage import LocalStorage

    await request(api, world)
    worker = Worker(
        LocalStorage(tmp_path, public_url="http://test", signing_key=b"k"),
        embedder,
        llm=FakeLLM({"proposals": [proposal("ATH-2")]}),
        bugs=bugs,
    )
    # No polling: it would re-index the hand-made vectors of the world
    worker.next_sync = float("inf")
    while await worker.run_once():
        pass
    assert (await stored(db)).status == "ready"


# HISTORY AND RATINGS


async def test_history_and_ratings(api, world, db, embedder, bugs):
    created = (await request(api, world)).json()
    await run(db, embedder, FakeLLM({"proposals": [proposal("ATH-2")]}), bugs)
    suggestion_url = url(world, suffix=f"/{created['bug_resolution_suggestion_id']}")

    viewer = auth_headers(world.viewer, world.organization_id)
    history = (await api.get(url(world), headers=viewer)).json()
    assert [item["status"] for item in history] == ["ready"]
    detail = (await api.get(suggestion_url, headers=viewer)).json()
    assert detail["proposals"][0]["reference_keys"] == ["ATH-2"]
    assert detail["similar_bugs"][0]["root_cause"] == "Caché"

    rated = await api.put(
        f"{suggestion_url}/feedback", json={"rating": "useful", "proposal_index": 0}, headers=viewer
    )
    assert rated.json()["my_feedback"] == {"rating": "useful", "proposal_index": 0, "comment": None}
    changed = await api.put(
        f"{suggestion_url}/feedback",
        json={"rating": "not_useful", "comment": "No aplica"},
        headers=viewer,
    )
    assert changed.json()["my_feedback"]["rating"] == "not_useful"
    assert (
        await db.execute(text("SELECT count(*) FROM rag.bug_resolution_feedback"))
    ).scalar_one() == 1
    # Each user sees their own rating
    other = await api.get(
        suggestion_url, headers=auth_headers(world.contributor, world.organization_id)
    )
    assert other.json()["my_feedback"] is None

    invalid = await api.put(
        f"{suggestion_url}/feedback", json={"rating": "useful", "proposal_index": 5}, headers=viewer
    )
    assert invalid.status_code == 422


async def test_history_is_not_visible_without_project_role(api, world):
    await request(api, world)
    response = await api.get(url(world), headers=auth_headers(world.member, world.organization_id))
    assert response.status_code == 404


async def test_deleting_the_bug_deletes_its_suggestions(api, world, db):
    await request(api, world)
    await db.execute(text("DELETE FROM core.tasks WHERE task_id = :id"), {"id": world.open_bug})
    await db.commit()
    assert (
        await db.execute(text("SELECT count(*) FROM rag.bug_resolution_suggestions"))
    ).scalar_one() == 0
