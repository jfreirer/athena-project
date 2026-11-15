"""Creating a project from a reviewed planning (POST /projects/from-plan)."""

import pytest
from sqlalchemy import func, select

from conftest import World, auth

from app.modules.projects.models import Project
from app.modules.tasks.models import Task
from app.modules.tasks.service import TaskService

PLAN = {
    "project": {"key": "NEW", "name": "Nuevo", "description": "Portal de clientes"},
    "epics": [
        {
            "title": "Autenticación",
            "description": "Login y registro",
            "tasks": [
                {"title": "Login", "estimate_minutes": 480},
                {"title": "Registro", "description": "Con email"},
            ],
        },
        {
            "title": "Facturación",
            "tasks": [{"title": "Descargar facturas", "estimate_minutes": 240}],
        },
    ],
}


async def test_creates_project_epics_and_tasks_in_order(client, world: World, db):
    response = await client.post(
        "/projects/from-plan", json=PLAN, headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 201, response.text
    project = response.json()
    assert (project["key"], project["name"], project["role"]) == ("NEW", "Nuevo", "admin")

    tasks = (
        await client.get(
            f"/projects/{project['project_id']}/tasks",
            params={"page_size": 100},
            headers=auth(world.admin_a, world.org_a),
        )
    ).json()["items"]
    rows = sorted(
        (
            task["number"],
            task["type"],
            task["title"],
            task["parent"] and task["parent"]["number"],
            task["estimate_minutes"],
        )
        for task in tasks
    )
    assert rows == [
        (1, "epic", "Autenticación", None, None),
        (2, "task", "Login", 1, 480),
        (3, "task", "Registro", 1, None),
        (4, "epic", "Facturación", None, None),
        (5, "task", "Descargar facturas", 4, 240),
    ]
    assert all(
        task["status"]["name"] == "Por hacer" and task["priority"] == "medium" for task in tasks
    )


async def test_a_project_manager_applies_a_plan_and_becomes_its_admin(client, world: World):
    response = await client.post(
        "/projects/from-plan", json=PLAN, headers=auth(world.member_a, world.org_a)
    )
    assert response.status_code == 201, response.text
    project = response.json()
    assert (project["key"], project["role"], project["created_by"]) == (
        "NEW",
        "admin",
        str(world.member_a.user_id),
    )


async def test_only_organization_members_apply_a_plan(client, world: World):
    response = await client.post(
        "/projects/from-plan", json=PLAN, headers=auth(world.outsider, world.org_a)
    )
    assert response.status_code == 403


async def test_duplicate_key(client, world: World, factory):
    await factory.project(world.org_a, "NEW", "Otro", world.admin_a)
    response = await client.post(
        "/projects/from-plan", json=PLAN, headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 409
    assert "key 'NEW'" in response.json()["detail"]


async def test_nothing_is_created_if_a_task_fails(client, world: World, db, monkeypatch):
    original = TaskService.create_task
    calls = 0

    async def failing(self, *args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise RuntimeError("boom")
        return await original(self, *args, **kwargs)

    monkeypatch.setattr(TaskService, "create_task", failing)
    with pytest.raises(RuntimeError):
        await client.post(
            "/projects/from-plan", json=PLAN, headers=auth(world.admin_a, world.org_a)
        )
    await db.rollback()
    assert (await db.execute(select(func.count()).select_from(Project))).scalar_one() == 0
    assert (await db.execute(select(func.count()).select_from(Task))).scalar_one() == 0


async def test_limits(client, world: World):
    too_many = {**PLAN, "epics": [{"title": "E", "tasks": [{"title": "T"}] * 151}]}
    response = await client.post(
        "/projects/from-plan", json=too_many, headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 422
