"""Internal endpoints (/internal/*): only rag-api, with the shared token."""

import uuid

import pytest
from pydantic import SecretStr

from conftest import auth

from app.core.config import settings
from app.modules.memberships.models import MembershipRole
from app.modules.tasks.models import TaskType

TOKEN = "internal-token-for-tests-0123456789abcdef"

# Any internal endpoint will do to check the token; this one with an empty request
PROBE = "/internal/tasks/effort"
NO_ITEMS = {"organization_id": str(uuid.uuid4()), "project_ids": [], "task_ids": []}


@pytest.fixture(autouse=True)
def internal_token(monkeypatch):
    monkeypatch.setattr(settings, "internal_api_token", SecretStr(TOKEN))


async def test_valid_token_is_accepted(client):
    response = await client.post(PROBE, json=NO_ITEMS, headers={"X-Internal-Token": TOKEN})
    assert response.status_code == 200
    assert response.json() == {"items": []}


@pytest.mark.parametrize("headers", [{}, {"X-Internal-Token": "wrong"}])
async def test_missing_or_wrong_token_is_rejected(client, headers):
    response = await client.post(PROBE, json=NO_ITEMS, headers=headers)
    assert response.status_code == 401


async def test_nothing_is_accepted_without_a_configured_token(client, monkeypatch):
    monkeypatch.setattr(settings, "internal_api_token", None)
    response = await client.post(PROBE, json=NO_ITEMS, headers={"X-Internal-Token": TOKEN})
    assert response.status_code == 401


async def test_internal_endpoints_are_hidden_from_the_public_schema(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert not [path for path in paths if path.startswith("/internal")]


# TASK EFFORT


async def test_task_effort(client, factory, world):
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    other = await factory.project(world.org_a, "OPS", "Ops", world.admin_a)
    task = await factory.task(project, "Exportar", world.admin_a, status="Hecho", estimate_minutes=120)
    subtask = await factory.task(
        project, "Botón", world.admin_a, type=TaskType.SUBTASK, parent=task
    )
    await factory.time_entry(task, world.admin_a, 60)
    await factory.time_entry(subtask, world.admin_a, 90)
    hidden = await factory.task(other, "Otro proyecto", world.admin_a)

    response = await client.post(
        "/internal/tasks/effort",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_ids": [str(project.project_id)],
            "task_ids": [str(task.task_id), str(hidden.task_id)],
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200
    [item] = response.json()["items"]
    assert item == {
        "task_id": str(task.task_id),
        "project_id": str(project.project_id),
        "project_key": "ATH",
        "project_name": "Athena",
        "key": "ATH-1",
        "type": "task",
        "title": "Exportar",
        "status_category": "done",
        "estimate_minutes": 120,
        "actual_minutes": 150,
    }


async def test_task_effort_never_crosses_organizations(client, factory, world):
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    task = await factory.task(project, "Exportar", world.admin_a)
    response = await client.post(
        "/internal/tasks/effort",
        json={
            "organization_id": str(world.org_b.organization_id),
            "project_ids": [str(project.project_id)],
            "task_ids": [str(task.task_id)],
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.json() == {"items": []}


async def test_finished_estimates_are_the_done_estimated_tasks_of_the_project(client, factory, world):
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    done = await factory.task(
        project, "Exportar", world.admin_a, status="Hecho", estimate_minutes=120
    )
    await factory.time_entry(done, world.admin_a, 90)
    await factory.task(project, "Abierta", world.admin_a, estimate_minutes=60)  # not finished
    await factory.task(project, "Sin estimar", world.admin_a, status="Hecho")  # no estimate
    await factory.task(
        project, "Subtarea", world.admin_a, type=TaskType.SUBTASK, parent=done, status="Hecho"
    )

    response = await client.post(
        "/internal/projects/estimate-candidates",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_id": str(project.project_id),
            "limit": 10,
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200
    [item] = response.json()["items"]
    assert (item["task_id"], item["title"], item["status_category"]) == (
        str(done.task_id),
        "Exportar",
        "done",
    )
    assert (item["estimate_minutes"], item["actual_minutes"]) == (120, 90)


async def test_task_assignees(client, factory, world):
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    await factory.project_member(project, world.member_a)
    other = await factory.project(world.org_a, "OPS", "Ops", world.admin_a)
    # Member of OPS only: never a member of ATH
    ops_only = await factory.user("ops@acme.test")
    await factory.membership(ops_only, world.org_a, MembershipRole.CONTRIBUTOR)
    await factory.project_member(other, ops_only)
    done = await factory.task(
        project, "Exportar", world.admin_a, status="Hecho", assignee_id=world.member_a.user_id
    )
    unassigned = await factory.task(project, "Sin responsable", world.admin_a, status="Hecho")
    # Member of OPS, not of ATH: the suggestion must not offer them for ATH
    elsewhere = await factory.task(
        other, "Otro proyecto", world.admin_a, status="Hecho", assignee_id=ops_only.user_id
    )

    response = await client.post(
        "/internal/tasks/assignees",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_id": str(project.project_id),
            "project_ids": [str(project.project_id), str(other.project_id)],
            "task_ids": [str(done.task_id), str(unassigned.task_id), str(elsewhere.task_id)],
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200
    by_task = {item["task_id"]: item for item in response.json()["items"]}
    assert by_task[str(done.task_id)] == {
        "task_id": str(done.task_id),
        "key": "ATH-1",
        "title": "Exportar",
        "status_category": "done",
        "assignee_id": str(world.member_a.user_id),
        "assignee_name": world.member_a.full_name or world.member_a.email,
        "assignee_is_member": True,
    }
    assert by_task[str(unassigned.task_id)]["assignee_id"] is None
    assert by_task[str(unassigned.task_id)]["assignee_name"] is None
    assert by_task[str(unassigned.task_id)]["assignee_is_member"] is False
    assert by_task[str(elsewhere.task_id)]["assignee_id"] == str(ops_only.user_id)
    assert by_task[str(elsewhere.task_id)]["assignee_is_member"] is False


# BUGS


@pytest.fixture
async def bugs(client, factory, world):
    """ATH: an open bug with comments, a fixed bug (closed through the API, so it has
    history), a duplicate one and an undocumented closed one. OPS: a fixed bug."""
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    other = await factory.project(world.org_a, "OPS", "Ops", world.admin_a)
    headers = auth(world.admin_a, world.org_a)
    url = f"/projects/{project.project_id}/tasks"

    async def bug(title: str, **details) -> dict:
        response = await client.post(
            url, headers=headers, json={"type": "bug", "title": title, "bug": details}
        )
        return response.json()

    open_bug = await bug("Login en blanco", steps_to_reproduce="1. Entrar", environment="Safari")
    for body in ("Primero", "Segundo", "Tercero"):
        await client.post(f"{url}/{open_bug['number']}/comments", headers=headers, json={"body": body})

    done = await factory.status(project, "Hecho")
    fixed = await bug("Login falla en Safari")
    await client.post(
        url,
        headers=headers,
        json={"type": "subtask", "title": "Invalidar caché", "parent_number": fixed["number"]},
    )
    await client.patch(
        f"{url}/{fixed['number']}",
        headers=headers,
        json={
            "status_id": str(done),
            "bug": {"resolution": "fixed", "root_cause": "x" * 3000, "fixed_in_version": "2.3"},
        },
    )
    duplicate = await bug("Duplicado")
    await client.patch(
        f"{url}/{duplicate['number']}",
        headers=headers,
        json={"status_id": str(done), "bug": {"resolution": "duplicate"}},
    )
    undocumented = await bug("Sin documentar")
    await client.patch(
        f"{url}/{undocumented['number']}", headers=headers, json={"status_id": str(done)}
    )
    foreign = await factory.task(other, "Otro proyecto", world.admin_a, type=TaskType.BUG, status="Hecho")
    return {
        "project": project,
        "open": open_bug,
        "fixed": fixed,
        "duplicate": duplicate,
        "undocumented": undocumented,
        "foreign": foreign,
    }


async def test_bug_snapshot(client, world, bugs):
    response = await client.post(
        "/internal/bugs/snapshot",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_id": str(bugs["project"].project_id),
            "number": bugs["open"]["number"],
            "max_comments": 2,
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200, response.text
    snapshot = response.json()
    assert (snapshot["key"], snapshot["type"], snapshot["status_category"]) == ("ATH-1", "bug", "todo")
    assert (snapshot["steps_to_reproduce"], snapshot["environment"]) == ("1. Entrar", "Safari")
    # The last two comments, oldest first
    assert [comment["body"] for comment in snapshot["comments"]] == ["Segundo", "Tercero"]


async def test_bug_snapshot_of_another_organization(client, world, bugs):
    response = await client.post(
        "/internal/bugs/snapshot",
        json={
            "organization_id": str(world.org_b.organization_id),
            "project_id": str(bugs["project"].project_id),
            "number": 1,
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 404


async def test_resolution_context(client, world, bugs):
    candidates = [bugs[name]["task_id"] for name in ("open", "fixed", "duplicate", "undocumented")]
    response = await client.post(
        "/internal/bugs/resolution-context",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_ids": [str(bugs["project"].project_id)],
            "task_ids": [*candidates, str(bugs["foreign"].task_id)],
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200, response.text
    items = {item["title"]: item for item in response.json()["items"]}
    # Not the open one, not the duplicate, not the one of another project
    assert set(items) == {"Login falla en Safari", "Sin documentar"}
    fixed = items["Login falla en Safari"]
    assert (fixed["resolution"], fixed["fixed_in_version"]) == ("fixed", "2.3")
    assert len(fixed["root_cause"]) == 2001 and fixed["root_cause"].endswith("…")
    assert fixed["subtasks"] == ["Invalidar caché"]
    assert fixed["closed_at"] is not None
    assert items["Sin documentar"]["resolution"] is None


# PROJECT STRUCTURE


async def test_project_structure(client, factory, world):
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    epic = await factory.task(project, "Login", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(
        project, "Formulario", world.admin_a, parent=epic, status="Hecho", estimate_minutes=60
    )
    await factory.task(project, "Botón", world.admin_a, type=TaskType.SUBTASK, parent=task)
    loose = await factory.task(project, "Suelta", world.admin_a)
    await factory.time_entry(task, world.admin_a, 90)
    hidden = await factory.project(world.org_b, "OTH", "Otra", world.admin_b)

    response = await client.post(
        "/internal/projects/structure",
        json={
            "organization_id": str(world.org_a.organization_id),
            "project_ids": [str(project.project_id), str(hidden.project_id)],
        },
        headers={"X-Internal-Token": TOKEN},
    )
    assert response.status_code == 200, response.text
    [structure] = response.json()["projects"]
    assert (structure["key"], structure["task_count"]) == ("ATH", 2)
    assert (structure["estimate_minutes"], structure["actual_minutes"]) == (60, 90)
    [epic_item] = structure["epics"]
    assert epic_item["key"] == "ATH-1"
    assert [(t["key"], t["status_category"], t["actual_minutes"]) for t in epic_item["tasks"]] == [
        ("ATH-2", "done", 90)
    ]
    assert [t["title"] for t in structure["tasks_without_epic"]] == [loose.title]
