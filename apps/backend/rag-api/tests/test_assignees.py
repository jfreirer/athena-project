"""Assignee suggestions: ranking of the people who finished similar work items, filters,
permissions and failures."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.domain_api_client import DomainApiUnavailable
from app.main import app
from app.modules.assignees.source import get_assignee_source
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
)


class FakeAssignees:
    """domain-api's /internal/tasks/assignees: the given items, limited to the tasks asked."""

    def __init__(self, items: list[dict]) -> None:
        self.items = items
        self.fail = False

    async def task_assignees(self, organization_id, project_id, project_ids, task_ids) -> list[dict]:
        if self.fail:
            raise DomainApiUnavailable("down")
        return [item for item in self.items if item["task_id"] in set(task_ids)]


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID
    tasks: dict[str, uuid.UUID]
    people: dict[str, uuid.UUID]
    items: list[dict]


# name -> (assignee, similarity, status, type)
TASKS = {
    "ana_1": ("ana", 0.95, "done", "task"),
    "ana_2": ("ana", 0.90, "done", "task"),
    "bob_1": ("bob", 0.92, "done", "task"),
    "carla_open": ("carla", 0.97, "in_progress", "task"),  # not finished
    "nobody": (None, 0.93, "done", "task"),  # unassigned
    "ana_far": ("ana", 0.40, "done", "task"),  # not similar enough
    "bob_bug": ("bob", 0.96, "done", "bug"),  # other type
    "dan_1": ("dan", 0.94, "done", "task"),  # not a member of the project
}
NAMES = {"ana": "Ana", "bob": "Bob", "carla": "Carla", "dan": "Dan"}


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    people = {}
    for name in NAMES:
        people[name] = await create_user(db, f"{name}@acme.test")
        if name == "dan":
            # Works in another organization's project only
            continue
        await add_membership(db, people[name], organization_id, "contributor")
        await add_project_member(db, project_id, people[name], organization_id, "member")
    contributor = await create_user(db, "contributor@acme.test")
    await add_membership(db, contributor, organization_id, "contributor")
    await add_project_member(db, project_id, contributor, organization_id, "member")
    viewer = await create_user(db, "viewer@acme.test")
    await add_membership(db, viewer, organization_id, "contributor")
    await add_project_member(db, project_id, viewer, organization_id, "viewer")
    people["contributor"] = contributor
    people["viewer"] = viewer

    tasks = {}
    items = []
    for number, (name, (assignee, similarity, status, task_type)) in enumerate(
        TASKS.items(), start=1
    ):
        task_id = await create_task(db, organization_id, project_id, number=number)
        tasks[name] = task_id
        await index_chunk(
            db,
            organization_id=organization_id,
            source_type="task",
            project_id=project_id,
            task_id=task_id,
            content=f"ATH-{number} · {name}",
            metadata={"key": f"ATH-{number}", "task_type": task_type},
            vector=vector_with_similarity(similarity, number),
        )
        items.append(
            {
                "task_id": task_id,
                "status_category": "done" if status == "done" else "in_progress",
                "assignee_id": people[assignee] if assignee else None,
                "assignee_name": NAMES[assignee] if assignee else None,
                "assignee_is_member": assignee not in (None, "dan"),
                "key": f"ATH-{number}",
                "title": name,
            }
        )
    await db.commit()
    return World(organization_id, project_id, tasks, people, items)


@pytest.fixture
def embedder() -> FakeEmbedder:
    embedder = FakeEmbedder()
    embedder.query_vector = axis_vector(0)
    return embedder


@pytest.fixture
def source(world) -> FakeAssignees:
    return FakeAssignees(world.items)


@pytest.fixture
async def api(db, embedder, source):
    app.dependency_overrides[_embedder_dependency] = lambda: embedder
    app.dependency_overrides[get_assignee_source] = lambda: source
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def suggest(api, world, user: str = "contributor", **body):
    return await api.post(
        f"/projects/{world.project_id}/assignee-suggestions",
        json={"type": "task", "title": "Exportar a Excel", **body},
        headers=auth_headers(world.people[user], world.organization_id),
    )


async def test_people_who_finished_similar_tasks_come_first(api, world):
    response = await suggest(api, world)
    assert response.status_code == 200, response.text
    candidates = response.json()["candidates"]
    assert [(c["name"], c["similar_tasks"]) for c in candidates] == [("Ana", 2), ("Bob", 1)]
    ana = candidates[0]
    assert ana["user_id"] == str(world.people["ana"])
    # Only the closest finished tasks are listed
    assert [reference["key"] for reference in ana["references"]] == ["ATH-1", "ATH-2"]
    assert ana["references"][0]["project_id"] == str(world.project_id)
    assert ana["references"][0]["similarity"] == pytest.approx(0.95, abs=1e-3)


async def test_open_unassigned_and_far_tasks_never_count(api, world):
    candidates = (await suggest(api, world)).json()["candidates"]
    keys = {reference["key"] for c in candidates for reference in c["references"]}
    # carla (open), the unassigned one and ana's far task are left out
    assert keys == {"ATH-1", "ATH-2", "ATH-3"}
    assert all(c["name"] != "Carla" for c in candidates)


async def test_only_members_of_the_project_are_suggested(api, world):
    # Dan finished a very similar task, but he is not a member of this project
    candidates = (await suggest(api, world)).json()["candidates"]
    assert "Dan" not in [c["name"] for c in candidates]


async def test_the_edited_task_is_never_a_candidate(api, world):
    candidates = (await suggest(api, world, task_id=str(world.tasks["ana_1"]))).json()[
        "candidates"
    ]
    # One finished task each now: the closest one (Bob's) goes first
    assert [(c["name"], c["similar_tasks"]) for c in candidates] == [("Bob", 1), ("Ana", 1)]
    ana = candidates[1]
    assert [reference["key"] for reference in ana["references"]] == ["ATH-2"]


async def test_bugs_are_suggested_from_bugs(api, world):
    candidates = (await suggest(api, world, type="bug")).json()["candidates"]
    assert [(c["name"], [r["key"] for r in c["references"]]) for c in candidates] == [
        ("Bob", ["ATH-7"])
    ]


async def test_nobody_similar_means_no_candidates(api, world, embedder):
    embedder.query_vector = axis_vector(50)
    response = await suggest(api, world)
    assert response.status_code == 200
    assert response.json() == {"candidates": []}


@pytest.mark.parametrize(("user", "expected"), [("viewer", 403), ("contributor", 200)])
async def test_permissions(api, world, user, expected):
    response = await suggest(api, world, user=user)
    assert response.status_code == expected


async def test_domain_api_down_is_a_503(api, world, source):
    source.fail = True
    response = await suggest(api, world)
    assert response.status_code == 503


async def test_draft_is_validated(api, world):
    response = await suggest(api, world, title="   ")
    assert response.status_code == 422
