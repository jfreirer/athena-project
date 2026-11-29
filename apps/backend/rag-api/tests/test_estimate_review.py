"""Estimate review: finished tasks whose estimate is outside the real time of their similar
finished tasks, from the stored vectors."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.modules.estimate_review.source import get_finished_estimates_source
from app.modules.estimates.effort import get_effort_source
from tests.fakes import FakeEffort, axis_vector, vector_with_similarity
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


class FakeFinished:
    def __init__(self, items: list[dict]) -> None:
        self.items = items

    async def finished_estimates(self, organization_id, project_id, limit) -> list[dict]:
        return [item for item in self.items if item["project_id"] == project_id][:limit]


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID
    viewer: uuid.UUID
    outsider: uuid.UUID
    tasks: dict[str, uuid.UUID]


# name -> (status, type, actual minutes, estimate, similarity to the reviewed task, axis)
# Similar finished work: a-d (and "fine", a reference of "low"); "low" sees the range 480-540
TASKS = {
    "a": ("done", "task", 480, None, 0.95, 1),
    "b": ("done", "task", 600, None, 0.90, 2),
    "c": ("done", "task", 540, None, 0.85, 3),
    "d": ("done", "task", 420, None, 0.82, 4),
    "low": ("done", "task", 300, 60, 1.0, 0),  # estimated 1h, the similar work took 8-10h
    "fine": ("done", "task", 500, 500, 1.0, 5),  # estimate inside the range
    "open": ("in_progress", "task", 0, 60, 1.0, 6),  # not finished
    "unindexed": ("done", "task", 300, 60, None, None),  # saved but not indexed
}


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    viewer = await create_user(db, "viewer@acme.test")
    outsider = await create_user(db, "outsider@acme.test")
    await add_membership(db, viewer, organization_id, "contributor")
    await add_membership(db, outsider, organization_id, "contributor")
    await add_project_member(db, project_id, viewer, organization_id, "member")

    tasks = {}
    for number, (name, (_, _, _, _, similarity, axis)) in enumerate(TASKS.items(), start=1):
        task_id = await create_task(db, organization_id, project_id, number=number)
        tasks[name] = task_id
        if similarity is not None:
            await index_chunk(
                db,
                organization_id=organization_id,
                source_type="task",
                project_id=project_id,
                task_id=task_id,
                content=f"ATH-{number} · {name}",
                metadata={"key": f"ATH-{number}", "task_type": "task"},
                vector=axis_vector(axis) if axis == 0 else vector_with_similarity(similarity, number),
            )
    await db.commit()
    return World(organization_id, project_id, viewer, outsider, tasks)


@pytest.fixture
def effort(world) -> FakeEffort:
    items = []
    for number, (name, (status, task_type, actual, estimate, _, _)) in enumerate(
        TASKS.items(), start=1
    ):
        items.append(
            {
                "task_id": world.tasks[name],
                "project_id": world.project_id,
                "project_key": "ATH",
                "project_name": "Athena",
                "key": f"ATH-{number}",
                "type": task_type,
                "title": name,
                "status_category": "done" if status == "done" else "in_progress",
                "estimate_minutes": estimate,
                "actual_minutes": actual,
            }
        )
    return FakeEffort(items)


@pytest.fixture
def finished(world, effort) -> FakeFinished:
    # Like domain-api's estimate candidates: finished tasks with an estimate
    return FakeFinished(
        [
            item
            for item in effort.items
            if item["status_category"] == "done" and item["estimate_minutes"] is not None
        ]
    )


@pytest.fixture
async def api(db, effort, finished):
    app.dependency_overrides[get_effort_source] = lambda: effort
    app.dependency_overrides[get_finished_estimates_source] = lambda: finished
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def task_review(api, world, name, user=None):
    return await api.get(
        f"/projects/{world.project_id}/tasks/{world.tasks[name]}/estimate-review",
        headers=auth_headers(user or world.viewer, world.organization_id),
    )


async def test_estimate_below_the_range_of_similar_finished_tasks_is_flagged(api, world):
    response = await task_review(api, world, "low")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["reviewable"] is True
    assert body["flagged"] is True
    assert body["direction"] == "below"
    assert body["range"] == {"min": 480, "max": 540}
    assert (body["estimate_minutes"], body["actual_minutes"]) == (60, 300)


async def test_estimate_inside_the_range_is_not_flagged(api, world):
    body = (await task_review(api, world, "fine")).json()
    assert body["reviewable"] is True
    assert body["flagged"] is False
    assert body["direction"] is None


async def test_only_finished_tasks_are_reviewed(api, world):
    body = (await task_review(api, world, "open")).json()
    assert body["reviewable"] is False
    assert body["reason"] == "not_finished"


async def test_a_task_not_indexed_yet_is_not_reviewed(api, world):
    body = (await task_review(api, world, "unindexed")).json()
    assert body["reviewable"] is False
    assert body["reason"] == "not_indexed"


async def test_project_listing_has_only_the_flagged_tasks(api, world):
    body = (
        await api.get(
            f"/projects/{world.project_id}/estimate-review",
            headers=auth_headers(world.viewer, world.organization_id),
        )
    ).json()
    assert [(item["key"], item["direction"]) for item in body["flagged"]] == [("ATH-5", "below")]
    assert body["checked"] == 2  # the two finished tasks with an estimate and a vector


async def test_outsiders_get_no_review(api, world):
    response = await task_review(api, world, "low", user=world.outsider)
    assert response.status_code in (403, 404)

