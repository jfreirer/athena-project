"""Estimate suggestions: references, calculation, permissions and failures."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.modules.estimates.calculator import (
    Confidence,
    Reference,
    estimate,
    round_minutes,
    weighted_quantile,
)
from app.modules.estimates.effort import get_effort_source
from app.modules.estimates.service import Draft
from app.modules.indexing.embeddings import _embedder_dependency
from tests.fakes import FakeEffort, FakeEmbedder, axis_vector, vector_with_similarity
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

# CALCULATOR


def reference(minutes: int, similarity: float = 0.8, weight: float | None = None) -> Reference:
    return Reference(
        task_id=uuid.uuid4(),
        key="ATH-1",
        title="T",
        project_id=uuid.uuid4(),
        project_name="P",
        type="task",
        estimate_minutes=None,
        actual_minutes=minutes,
        similarity=similarity,
        weight=similarity if weight is None else weight,
    )


def test_weighted_quantile():
    assert weighted_quantile([60, 120, 600], [1, 1, 1], 0.5) == 120
    # A heavy reference pulls the median
    assert weighted_quantile([60, 120, 600], [1, 1, 5], 0.5) == 600
    assert weighted_quantile([60, 120], [1, 1], 0.5) == 60


def test_round_minutes():
    assert [round_minutes(value) for value in (1, 44, 46, 539)] == [30, 30, 60, 540]


def test_estimate_and_confidence():
    result = estimate([reference(minutes, 0.75) for minutes in (240, 300, 360, 600, 900)])
    assert (result.suggested_minutes, result.min_minutes, result.max_minutes) == (360, 300, 600)
    assert result.confidence is Confidence.MEDIUM
    assert estimate([reference(60, 0.9)] * 5).confidence is Confidence.HIGH
    assert estimate([reference(60, 0.66)] * 3).confidence is Confidence.LOW


def test_draft_text_like_the_indexed_tasks():
    draft = Draft(
        type="bug", title="Login en blanco", steps_to_reproduce="1. Entrar", environment="Safari"
    )
    assert (
        draft.text()
        == "bug · Login en blanco\n\nPasos para reproducir:\n1. Entrar\n\nEntorno: Safari"
    )
    assert Draft(type="task", title="Exportar").text() == "tarea · Exportar"


# ENDPOINT


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID
    other_project_id: uuid.UUID  # contributor has no role here
    tasks: dict[str, uuid.UUID]
    contributor: uuid.UUID
    viewer: uuid.UUID
    member: uuid.UUID
    admin: uuid.UUID


# name -> (project, similarity, status, type, actual minutes, estimate)
TASKS = {
    "a": ("ATH", 0.95, "done", "task", 480, 300),
    "b": ("ATH", 0.90, "done", "task", 600, 480),
    "c": ("ATH", 0.85, "done", "task", 540, None),
    "d": ("ATH", 0.82, "done", "task", 420, 420),
    "open": ("ATH", 0.97, "in_progress", "task", 300, None),  # not finished
    "bug": ("ATH", 0.96, "done", "bug", 120, None),  # other type
    "no_hours": ("ATH", 0.93, "done", "task", 0, 60),  # nothing logged
    "far": ("ATH", 0.40, "done", "task", 9000, None),  # not similar enough
    "hidden": ("OPS", 0.99, "done", "task", 60, None),  # project not visible
}


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    users = {
        name: await create_user(db, f"{name}@acme.test")
        for name in ("contributor", "viewer", "member", "admin")
    }
    await add_membership(db, users["admin"], organization_id, "admin")
    for name in ("contributor", "viewer", "member"):
        await add_membership(db, users[name], organization_id, "contributor")
    await add_project_member(db, project_id, users["contributor"], organization_id, "member")
    await add_project_member(db, project_id, users["viewer"], organization_id, "viewer")

    tasks = {}
    for number, (name, (project, similarity, _, task_type, _, _)) in enumerate(
        TASKS.items(), start=1
    ):
        task_project = project_id if project == "ATH" else other_project_id
        task_id = await create_task(db, organization_id, task_project, number=number)
        tasks[name] = task_id
        await index_chunk(
            db,
            organization_id=organization_id,
            source_type="task",
            project_id=task_project,
            task_id=task_id,
            content=f"{project}-{number} · {name}",
            metadata={"key": f"{project}-{number}", "task_type": task_type},
            vector=vector_with_similarity(similarity, number),
        )
    await db.commit()
    return World(organization_id, project_id, other_project_id, tasks, **users)


@pytest.fixture
def effort(world) -> FakeEffort:
    items = []
    for number, (name, (project, _, status, task_type, minutes, estimate_minutes)) in enumerate(
        TASKS.items(), start=1
    ):
        items.append(
            {
                "task_id": world.tasks[name],
                "project_id": world.project_id if project == "ATH" else world.other_project_id,
                "project_key": project,
                "project_name": project,
                "key": f"{project}-{number}",
                "type": task_type,
                "title": name,
                "status_category": status,
                "estimate_minutes": estimate_minutes,
                "actual_minutes": minutes,
            }
        )
    return FakeEffort(items)


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    return embedder


@pytest.fixture
async def api(db, embedder, effort):
    app.dependency_overrides[_embedder_dependency] = lambda: embedder
    app.dependency_overrides[get_effort_source] = lambda: effort
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def suggest(api, world, user: str = "contributor", **body):
    return await api.post(
        f"/projects/{world.project_id}/estimate-suggestions",
        json={"type": "task", "title": "Exportar a Excel", **body},
        headers=auth_headers(getattr(world, user), world.organization_id),
    )


async def test_suggestion_from_similar_finished_tasks(api, world, embedder):
    response = await suggest(api, world, description="Botón en el backlog")
    assert response.status_code == 200, response.text
    suggestion = response.json()
    assert [reference["title"] for reference in suggestion["references"]] == ["a", "b", "c", "d"]
    # Weighted median and quartiles of 480, 600, 540, 420 (weights: similarities)
    assert suggestion["suggested_minutes"] == 480
    assert suggestion["range"] == {"min": 480, "max": 600}
    assert suggestion["confidence"] == "medium"
    assert suggestion["reason"] is None
    first = suggestion["references"][0]
    assert (first["key"], first["estimate_minutes"], first["actual_minutes"]) == ("ATH-1", 300, 480)
    assert first["similarity"] == pytest.approx(0.95, abs=1e-3)
    assert embedder.queries == ["tarea · Exportar a Excel\n\nBotón en el backlog"]


async def test_only_visible_projects_are_asked_to_domain_api(api, world, effort):
    await suggest(api, world)
    [call] = effort.calls
    assert call["project_ids"] == [world.project_id]
    assert world.tasks["hidden"] not in call["task_ids"]
    assert world.tasks["far"] not in call["task_ids"]


async def test_admin_sees_every_project(api, world):
    response = await suggest(api, world, user="admin")
    titles = [reference["title"] for reference in response.json()["references"]]
    # Visible for the admin, but weighs less than the references of the same project
    assert titles == ["a", "b", "c", "d", "hidden"]


async def test_the_edited_task_is_never_a_reference(api, world):
    response = await suggest(api, world, task_id=str(world.tasks["a"]))
    titles = [reference["title"] for reference in response.json()["references"]]
    assert titles == ["b", "c", "d"]


async def test_bugs_are_estimated_from_bugs(api, world):
    response = await suggest(api, world, type="bug")
    suggestion = response.json()
    assert suggestion["suggested_minutes"] is None
    assert suggestion["reason"] == "not_enough_references"
    assert [reference["title"] for reference in suggestion["references"]] == ["bug"]


@pytest.mark.parametrize(("user", "expected"), [("viewer", 403), ("member", 404), ("admin", 200)])
async def test_permissions(api, world, user, expected):
    assert (await suggest(api, world, user=user)).status_code == expected


@pytest.mark.parametrize("failing", ["embedder", "effort"])
async def test_dependencies_down(api, world, embedder, effort, failing):
    (embedder if failing == "embedder" else effort).fail = True
    assert (await suggest(api, world)).status_code == 503


async def test_draft_is_validated(api, world):
    assert (await suggest(api, world, type="epic")).status_code == 422
    assert (await suggest(api, world, title="  ")).status_code == 422
