"""Related content of a saved work item: similar tasks and documents, from the stored vectors."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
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
    insert_returning,
)


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID
    other_project_id: uuid.UUID
    viewer: uuid.UUID
    outsider: uuid.UUID
    own: uuid.UUID  # the task we ask about
    close: uuid.UUID  # similar, same project
    far: uuid.UUID  # not similar enough
    hidden: uuid.UUID  # similar, in a project the viewer cannot see
    unindexed: uuid.UUID  # saved but not indexed yet


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    viewer = await create_user(db, "viewer@acme.test")
    outsider = await create_user(db, "outsider@acme.test")
    await add_membership(db, viewer, organization_id, "contributor")
    await add_membership(db, outsider, organization_id, "contributor")
    await add_project_member(db, project_id, viewer, organization_id, "member")

    tasks = {}
    # name -> (project, number, similarity to the asked task)
    for name, (project, number, similarity) in {
        "own": (project_id, 1, 1.0),
        "close": (project_id, 2, 0.9),
        "far": (project_id, 3, 0.3),
        "hidden": (other_project_id, 4, 0.95),
    }.items():
        task_id = await create_task(db, organization_id, project, number=number)
        tasks[name] = task_id
        await index_chunk(
            db,
            organization_id=organization_id,
            source_type="task",
            project_id=project,
            task_id=task_id,
            content=f"ATH-{number} · {name}",
            metadata={"key": f"ATH-{number}", "task_type": "task"},
            vector=axis_vector(0) if name == "own" else vector_with_similarity(similarity, number),
        )
    tasks["unindexed"] = await create_task(db, organization_id, project_id, number=5)

    document_id = await insert_returning(
        db,
        "INSERT INTO rag.documents (organization_id, scope, title)"
        " VALUES (:organization_id, 'organization', 'Manual de exportación') RETURNING document_id",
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
        content="Cómo exportar a Excel",
        vector=vector_with_similarity(0.8, 9),
    )
    await db.commit()
    return World(
        organization_id,
        project_id,
        other_project_id,
        viewer,
        outsider,
        tasks["own"],
        tasks["close"],
        tasks["far"],
        tasks["hidden"],
        tasks["unindexed"],
    )


@pytest.fixture
def effort(world) -> FakeEffort:
    items = []
    for number, (task_id, project_id, status, title) in enumerate(
        [
            (world.close, world.project_id, "done", "Exportar a PDF"),
            (world.far, world.project_id, "todo", "Otra cosa"),
            (world.hidden, world.other_project_id, "done", "Exportar en OPS"),
        ],
        start=2,
    ):
        items.append(
            {
                "task_id": task_id,
                "project_id": project_id,
                "project_key": "ATH" if project_id == world.project_id else "OPS",
                "project_name": "Athena" if project_id == world.project_id else "Ops",
                "key": f"{'ATH' if project_id == world.project_id else 'OPS'}-{number}",
                "type": "task",
                "title": title,
                "status_category": status,
                "estimate_minutes": None,
                "actual_minutes": 0,
            }
        )
    return FakeEffort(items)


@pytest.fixture
async def api(db, effort):
    app.dependency_overrides[get_effort_source] = lambda: effort
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def related(api, world, task_id, user=None):
    return await api.get(
        f"/projects/{world.project_id}/tasks/{task_id}/related",
        headers=auth_headers(user or world.viewer, world.organization_id),
    )


async def test_similar_tasks_and_documents_without_the_task_itself(api, world):
    response = await related(api, world, world.own)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["indexed"] is True
    # Only the close one: the far task is under the threshold, the hidden project is not visible
    assert [(t["key"], t["title"]) for t in body["tasks"]] == [("ATH-2", "Exportar a PDF")]
    assert body["tasks"][0]["similarity"] == pytest.approx(0.9, abs=1e-3)
    assert body["tasks"][0]["project_name"] == "Athena"
    assert body["tasks"][0]["project_key"] == "ATH"
    assert [(d["title"], d["project_id"]) for d in body["documents"]] == [
        ("Manual de exportación", None)
    ]


async def test_a_task_not_indexed_yet_has_nothing_related(api, world):
    body = (await related(api, world, world.unindexed)).json()
    assert body == {"indexed": False, "tasks": [], "documents": []}


async def test_someone_outside_the_project_gets_no_related_items(api, world):
    response = await related(api, world, world.own, user=world.outsider)
    assert response.status_code in (403, 404)
