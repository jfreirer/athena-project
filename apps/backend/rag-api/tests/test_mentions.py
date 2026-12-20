"""Mentions: the tasks and comments whose indexed text names a work item by its key."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from tests.fakes import axis_vector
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
    target_id: uuid.UUID
    viewer: uuid.UUID
    outsider: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    target_id = await create_task(db, organization_id, project_id, number=12)
    mentioning_id = await create_task(db, organization_id, project_id, number=3)
    commenting_id = await create_task(db, organization_id, project_id, number=5)
    prefix_id = await create_task(db, organization_id, project_id, number=7)
    ops_id = await create_task(db, organization_id, other_project_id, number=1)
    viewer = await create_user(db, "viewer@acme.test")
    outsider = await create_user(db, "outsider@acme.test")
    await add_membership(db, viewer, organization_id, "contributor")
    await add_membership(db, outsider, organization_id, "contributor")
    await add_project_member(db, project_id, viewer, organization_id, "member")

    async def chunk(source_type, task, project, content, **extra):
        await index_chunk(
            db,
            organization_id=organization_id,
            source_type=source_type,
            project_id=project,
            task_id=task,
            content=content,
            vector=axis_vector(1),
            **extra,
        )

    await chunk("task", mentioning_id, project_id, "ATH-3 · Revisar antes ATH-12 en producción")
    comment_id = await insert_returning(
        db,
        "INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body)"
        " VALUES (:organization_id, :project_id, :task_id, :author, 'mirar ATH-12 primero')"
        " RETURNING comment_id",
        organization_id=organization_id,
        project_id=project_id,
        task_id=commenting_id,
        author=viewer,
    )
    await chunk(
        "comment",
        commenting_id,
        project_id,
        "Comentario de Ana en ATH-5 · A task: mirar ATH-12 primero",
        comment_id=comment_id,
    )
    await chunk("task", prefix_id, project_id, "ATH-7 · Ver ATH-123, otra cosa")
    await chunk("task", target_id, project_id, "ATH-12 · se nombra a sí misma ATH-12")
    await chunk("task", ops_id, other_project_id, "OPS-1 · depende de ATH-12")
    await db.commit()

    return World(
        organization_id=organization_id,
        project_id=project_id,
        other_project_id=other_project_id,
        target_id=target_id,
        viewer=viewer,
        outsider=outsider,
    )


@pytest.fixture
async def api(db):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


async def mentions(api, world, user):
    return await api.get(
        f"/projects/{world.project_id}/tasks/{world.target_id}/mentions",
        headers=auth_headers(user, world.organization_id),
    )


async def test_tasks_and_comments_that_name_the_key_are_mentions(api, world):
    response = await mentions(api, world, world.viewer)
    assert response.status_code == 200, response.text
    body = response.json()
    assert sorted(item["key"] for item in body) == ["ATH-3", "ATH-5"]
    assert all("ATH-12" in item["excerpt"] for item in body)


async def test_the_item_does_not_mention_itself_nor_longer_numbers(api, world):
    body = (await mentions(api, world, world.viewer)).json()
    keys = [item["key"] for item in body]
    assert "ATH-12" not in keys
    assert "ATH-7" not in keys


async def test_mentions_from_projects_the_user_cannot_see_are_left_out(api, world, db):
    body = (await mentions(api, world, world.viewer)).json()
    assert "OPS-1" not in [item["key"] for item in body]

    await add_project_member(db, world.other_project_id, world.viewer, world.organization_id, "member")
    await db.commit()
    body = (await mentions(api, world, world.viewer)).json()
    assert "OPS-1" in [item["key"] for item in body]


async def test_outsiders_get_no_mentions(api, world):
    response = await mentions(api, world, world.outsider)
    assert response.status_code in (403, 404)
