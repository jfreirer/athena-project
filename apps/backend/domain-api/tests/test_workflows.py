"""Workflows: per-project statuses and allowed transitions.

Reading: any project role. Changing: project admin (or organization admin). Task
status changes must follow a transition of the project's workflow.
"""

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from conftest import Factory, World, auth

from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import BugDetails, TaskType
from app.modules.workflows.models import WorkflowStatus


@pytest.fixture
async def project(world: World, factory: Factory) -> Project:
    """ATH of org_a: admin_a is project admin, member_a project member."""
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(project, world.member_a, ProjectRole.MEMBER)
    return project


def url(project: Project, path: str = "") -> str:
    return f"/projects/{project.project_id}/workflow{path}"


def tasks_url(project: Project, number: int | None = None) -> str:
    base = f"/projects/{project.project_id}/tasks"
    return base if number is None else f"{base}/{number}"


async def workflow(client, project: Project, user, world: World) -> dict:
    response = await client.get(url(project), headers=auth(user, world.org_a))
    assert response.status_code == 200
    return response.json()


def names(body: dict) -> list[str]:
    return [status["name"] for status in body["statuses"]]


def transition_names(body: dict) -> set[tuple[str, str]]:
    by_id = {status["status_id"]: status["name"] for status in body["statuses"]}
    return {(by_id[t["from_status_id"]], by_id[t["to_status_id"]]) for t in body["transitions"]}


# Default workflow


async def test_new_projects_get_the_default_workflow(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    project = (await client.post("/projects", headers=headers, json={"key": "NEW", "name": "New"})).json()
    body = (await client.get(f"/projects/{project['project_id']}/workflow", headers=headers)).json()

    assert [(s["name"], s["category"], s["position"], s["is_initial"], s["task_count"]) for s in body["statuses"]] == [
        ("Por hacer", "todo", 0, True, 0),
        ("En curso", "in_progress", 1, False, 0),
        ("En revisión", "in_progress", 2, False, 0),
        ("Hecho", "done", 3, False, 0),
    ]
    assert len(body["transitions"]) == 12  # every status to every other one

    task = (
        await client.post(f"/projects/{project['project_id']}/tasks", headers=headers, json={"title": "T"})
    ).json()
    assert task["status"]["name"] == "Por hacer"


async def test_workflow_permissions(client, world: World, project: Project, factory: Factory):
    viewer = await factory.user("viewer@a.example.com")
    await factory.membership(viewer, world.org_a, MembershipRole.MEMBER)
    await factory.project_member(project, viewer, ProjectRole.VIEWER)

    assert names(await workflow(client, project, viewer, world))[0] == "Por hacer"
    for user in (viewer, world.member_a):
        response = await client.post(
            url(project, "/statuses"),
            headers=auth(user, world.org_a),
            json={"name": "Bloqueado", "category": "in_progress"},
        )
        assert response.status_code == 403
    # Another organization does not see it at all
    response = await client.get(url(project), headers=auth(world.admin_b, world.org_b))
    assert response.status_code == 404


# Statuses


async def test_create_status(client, world: World, project: Project):
    headers = auth(world.admin_a, world.org_a)
    response = await client.post(
        url(project, "/statuses"), headers=headers, json={"name": " Bloqueado ", "category": "in_progress"}
    )
    assert response.status_code == 201
    assert (response.json()["name"], response.json()["position"], response.json()["is_initial"]) == (
        "Bloqueado",
        4,
        False,
    )
    response = await client.post(
        url(project, "/statuses"),
        headers=headers,
        json={"name": "Archivado", "category": "done", "connect_all": False, "is_initial": True},
    )
    assert response.status_code == 201

    body = await workflow(client, project, world.admin_a, world)
    assert names(body) == ["Por hacer", "En curso", "En revisión", "Hecho", "Bloqueado", "Archivado"]
    assert [s["name"] for s in body["statuses"] if s["is_initial"]] == ["Archivado"]
    pairs = transition_names(body)
    assert ("Bloqueado", "Hecho") in pairs and ("Por hacer", "Bloqueado") in pairs
    assert not any("Archivado" in pair for pair in pairs)
    assert len(pairs) == 12 + 8

    response = await client.post(
        url(project, "/statuses"), headers=headers, json={"name": "HECHO", "category": "done"}
    )
    assert response.status_code == 409


async def test_update_status(client, world: World, project: Project, factory: Factory):
    headers = auth(world.admin_a, world.org_a)
    review = await factory.status(project, "En revisión")
    status_url = url(project, f"/statuses/{review.status_id}")

    response = await client.patch(status_url, headers=headers, json={"name": "QA", "is_initial": True})
    assert (response.status_code, response.json()["name"], response.json()["is_initial"]) == (200, "QA", True)
    body = await workflow(client, project, world.admin_a, world)
    assert [s["name"] for s in body["statuses"] if s["is_initial"]] == ["QA"]

    assert (await client.patch(status_url, headers=headers, json={"is_initial": False})).status_code == 422
    assert (await client.patch(status_url, headers=headers, json={"name": "hecho"})).status_code == 409
    assert (await client.patch(status_url, headers=headers, json={"category": None})).status_code == 422
    other = await factory.project(world.org_a, "WEB", "Web", world.admin_a)
    foreign = await factory.status(other, "Hecho")
    response = await client.patch(url(project, f"/statuses/{foreign.status_id}"), headers=headers, json={"name": "X"})
    assert response.status_code == 404


async def test_category_drives_the_progress(client, world: World, project: Project, factory: Factory):
    epic = await factory.task(project, "Epic", world.admin_a, type=TaskType.EPIC)
    await factory.task(project, "A", world.admin_a, parent=epic, status="En revisión")
    review = await factory.status(project, "En revisión")
    headers = auth(world.admin_a, world.org_a)

    assert (await client.get(tasks_url(project, epic.number), headers=headers)).json()["done_child_count"] == 0
    await client.patch(url(project, f"/statuses/{review.status_id}"), headers=headers, json={"category": "done"})
    assert (await client.get(tasks_url(project, epic.number), headers=headers)).json()["done_child_count"] == 1


async def test_reorder_statuses(client, world: World, project: Project):
    headers = auth(world.admin_a, world.org_a)
    body = await workflow(client, project, world.admin_a, world)
    ids = [s["status_id"] for s in body["statuses"]]

    response = await client.put(url(project, "/statuses/order"), headers=headers, json={"status_ids": ids[:3]})
    assert response.status_code == 422
    response = await client.put(
        url(project, "/statuses/order"), headers=headers, json={"status_ids": [ids[0], ids[0], *ids[1:3]]}
    )
    assert response.status_code == 422
    response = await client.put(url(project, "/statuses/order"), headers=headers, json={"status_ids": ids[::-1]})
    assert response.status_code == 204
    assert names(await workflow(client, project, world.admin_a, world)) == [
        "Hecho",
        "En revisión",
        "En curso",
        "Por hacer",
    ]


async def test_delete_status(client, world: World, project: Project, factory: Factory):
    headers = auth(world.admin_a, world.org_a)
    initial = await factory.status(project, "Por hacer")
    review = await factory.status(project, "En revisión")
    done = await factory.status(project, "Hecho")
    task = await factory.task(project, "In review", world.admin_a, status="En revisión")

    response = await client.delete(url(project, f"/statuses/{initial.status_id}"), headers=headers)
    assert response.status_code == 409
    assert "initial" in response.json()["detail"]

    review_url = url(project, f"/statuses/{review.status_id}")
    response = await client.delete(review_url, headers=headers)
    assert (response.status_code, response.json()["detail"]) == (
        409,
        "1 tasks are in this status: choose a status to move them to",
    )
    response = await client.delete(review_url, headers=headers, params={"move_tasks_to": str(review.status_id)})
    assert response.status_code == 422

    response = await client.delete(review_url, headers=headers, params={"move_tasks_to": str(done.status_id)})
    assert response.status_code == 204
    body = await workflow(client, project, world.admin_a, world)
    assert names(body) == ["Por hacer", "En curso", "Hecho"]
    assert len(body["transitions"]) == 6
    moved = (await client.get(tasks_url(project, task.number), headers=headers)).json()
    assert (moved["status"]["name"], moved["updated_by"]) == ("Hecho", str(world.admin_a.user_id))

    assert (await client.delete(review_url, headers=headers)).status_code == 404


async def test_database_keeps_statuses_in_use(world: World, project: Project, factory: Factory, db):
    await factory.task(project, "Task", world.admin_a)
    status = await factory.status(project, "Por hacer")
    await db.delete(status)
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


async def test_only_one_initial_status_per_project(world: World, project: Project, factory: Factory, db):
    status = await factory.status(project, "Hecho")
    status.is_initial = True
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


# Transitions


async def restrict(client, project: Project, world: World, factory: Factory, *pairs: tuple[str, str]):
    """Replaces the transitions of the project with ``pairs`` (status names)."""
    ids = {name: (await factory.status(project, name)).status_id for pair in pairs for name in pair}
    response = await client.put(
        url(project, "/transitions"),
        headers=auth(world.admin_a, world.org_a),
        json={
            "transitions": [
                {"from_status_id": str(ids[a]), "to_status_id": str(ids[b])} for a, b in pairs
            ]
        },
    )
    assert response.status_code == 200
    return response.json()


async def test_tasks_follow_the_transitions(client, world: World, project: Project, factory: Factory):
    # Por hacer -> En curso -> En revisión -> Hecho, and back from review to in progress
    await restrict(
        client,
        project,
        world,
        factory,
        ("Por hacer", "En curso"),
        ("En curso", "En revisión"),
        ("En revisión", "En curso"),
        ("En revisión", "Hecho"),
        ("En curso", "En revisión"),  # duplicates are ignored
    )
    body = await workflow(client, project, world.admin_a, world)
    assert len(body["transitions"]) == 4

    task = await factory.task(project, "Task", world.admin_a)
    headers = auth(world.member_a, world.org_a)
    status_ids = {s["name"]: s["status_id"] for s in body["statuses"]}

    async def move(name: str):
        return await client.patch(
            tasks_url(project, task.number), headers=headers, json={"status_id": status_ids[name]}
        )

    response = await move("Hecho")
    assert (response.status_code, response.json()["detail"]) == (
        409,
        "The workflow does not allow moving from 'Por hacer' to 'Hecho'",
    )
    for name in ("En curso", "En revisión", "En curso", "En revisión", "Hecho"):
        response = await move(name)
        assert (response.status_code, response.json()["status"]["name"]) == (200, name)
    # Staying in the same status is not a transition
    assert (await move("Hecho")).status_code == 200
    # No way back from done in this workflow, not even for an organization admin
    response = await client.patch(
        tasks_url(project, task.number),
        headers=auth(world.superadmin, world.org_a),
        json={"status_id": status_ids["Por hacer"]},
    )
    assert response.status_code == 409


async def test_invalid_transitions(client, world: World, project: Project, factory: Factory):
    headers = auth(world.admin_a, world.org_a)
    todo = await factory.status(project, "Por hacer")
    other = await factory.project(world.org_a, "WEB", "Web", world.admin_a)
    foreign = await factory.status(other, "Hecho")

    for from_id, to_id in ((todo.status_id, todo.status_id), (todo.status_id, foreign.status_id)):
        response = await client.put(
            url(project, "/transitions"),
            headers=headers,
            json={"transitions": [{"from_status_id": str(from_id), "to_status_id": str(to_id)}]},
        )
        assert response.status_code == 422
    # Nothing changed
    assert len((await workflow(client, project, world.admin_a, world))["transitions"]) == 12


async def test_status_must_belong_to_the_project(client, world: World, project: Project, factory: Factory):
    other = await factory.project(world.org_a, "WEB", "Web", world.admin_a)
    foreign = await factory.status(other, "Hecho")
    headers = auth(world.member_a, world.org_a)

    response = await client.post(
        tasks_url(project), headers=headers, json={"title": "T", "status_id": str(foreign.status_id)}
    )
    assert (response.status_code, response.json()["detail"]) == (422, "The status does not exist in this project")

    task = await factory.task(project, "Task", world.admin_a)
    response = await client.patch(
        tasks_url(project, task.number), headers=headers, json={"status_id": str(foreign.status_id)}
    )
    assert response.status_code == 422


async def test_create_in_any_status(client, world: World, project: Project, factory: Factory):
    """Creating in a status (e.g. from a board column) is not a transition."""
    await restrict(client, project, world, factory, ("Por hacer", "En curso"))
    done = await factory.status(project, "Hecho")
    response = await client.post(
        tasks_url(project),
        headers=auth(world.member_a, world.org_a),
        json={"title": "Already done", "status_id": str(done.status_id)},
    )
    assert (response.status_code, response.json()["status"]["name"]) == (201, "Hecho")


# Bugs


# Resolution fields of a bug that has not been documented
UNRESOLVED = {"resolution": None, "root_cause": None, "resolution_summary": None, "fixed_in_version": None}


async def test_bugs_have_their_own_details(client, world: World, project: Project):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(
        tasks_url(project),
        headers=headers,
        json={
            "type": "bug",
            "title": "Login fails on Safari",
            "priority": "high",
            "bug": {
                "severity": "critical",
                "steps_to_reproduce": "1. Open /login\n2. Submit",
                "environment": " Safari 18 / macOS 15 ",
                "affected_version": "1.4.0",
            },
        },
    )
    assert response.status_code == 201
    bug = response.json()
    assert (bug["type"], bug["identifier"]) == ("bug", "ATH-1")
    assert bug["bug"] == {
        "severity": "critical",
        "steps_to_reproduce": "1. Open /login\n2. Submit",
        "environment": "Safari 18 / macOS 15",
        "affected_version": "1.4.0",
        **UNRESOLVED,
    }

    # Defaults when the details are omitted
    response = await client.post(tasks_url(project), headers=headers, json={"type": "bug", "title": "Typo"})
    assert response.json()["bug"] == {
        "severity": "major",
        "steps_to_reproduce": None,
        "environment": None,
        "affected_version": None,
        **UNRESOLVED,
    }

    # Partial update: only the fields sent; null clears text fields
    response = await client.patch(
        tasks_url(project, 1), headers=headers, json={"bug": {"severity": "minor", "environment": None}}
    )
    body = response.json()
    assert (body["bug"]["severity"], body["bug"]["environment"], body["bug"]["affected_version"]) == (
        "minor",
        None,
        "1.4.0",
    )
    assert body["updated_by"] == str(world.member_a.user_id)
    assert body["updated_at"] > bug["updated_at"]
    response = await client.patch(tasks_url(project, 1), headers=headers, json={"bug": {"severity": None}})
    assert response.status_code == 422


async def test_only_bugs_have_bug_details(client, world: World, project: Project, factory: Factory, db):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(
        tasks_url(project), headers=headers, json={"title": "Task", "bug": {"severity": "minor"}}
    )
    assert (response.status_code, response.json()["detail"]) == (422, "Only bugs have bug details")

    task = await factory.task(project, "Task", world.admin_a)
    response = await client.patch(
        tasks_url(project, task.number), headers=headers, json={"bug": {"severity": "minor"}}
    )
    assert response.status_code == 422

    # The database rejects them too
    db.add(BugDetails(task_id=task.task_id, organization_id=task.organization_id, severity="minor"))
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


async def test_bug_hierarchy(client, world: World, project: Project, factory: Factory, db):
    epic = await factory.task(project, "Epic", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(project, "Task", world.admin_a)
    headers = auth(world.member_a, world.org_a)

    response = await client.post(
        tasks_url(project), headers=headers, json={"type": "bug", "title": "Bug", "parent_number": epic.number}
    )
    assert (response.status_code, response.json()["parent"]["number"]) == (201, epic.number)
    bug_number = response.json()["number"]
    response = await client.post(
        tasks_url(project), headers=headers, json={"type": "bug", "title": "Bug", "parent_number": task.number}
    )
    assert (response.status_code, response.json()["detail"]) == (422, "The parent of a bug must be an epic")
    response = await client.post(
        tasks_url(project), headers=headers, json={"type": "subtask", "title": "Fix", "parent_number": bug_number}
    )
    assert response.status_code == 201

    # Deleting the bug deletes its subtasks and its details
    response = await client.delete(tasks_url(project, bug_number), headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 204
    assert (await db.execute(select(func.count()).select_from(BugDetails))).scalar_one() == 0


async def test_filter_bugs_by_severity(client, world: World, project: Project):
    headers = auth(world.member_a, world.org_a)
    for severity in ("blocker", "minor", "critical"):
        await client.post(
            tasks_url(project),
            headers=headers,
            json={"type": "bug", "title": severity, "bug": {"severity": severity}},
        )
    await client.post(tasks_url(project), headers=headers, json={"title": "Task"})
    body = (
        await client.get(tasks_url(project), headers=headers, params={"severity": ["blocker", "critical"]})
    ).json()
    assert [t["title"] for t in body["items"]] == ["blocker", "critical"]
    body = (await client.get(tasks_url(project), headers=headers, params={"type": "bug"})).json()
    assert body["total"] == 3


async def test_deleting_a_project_with_tasks_and_workflow(client, world: World, project: Project, factory: Factory, db):
    await factory.task(project, "Task", world.admin_a, status="Hecho")
    response = await client.delete(f"/projects/{project.project_id}", headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 204
    assert (await db.execute(select(func.count()).select_from(WorkflowStatus))).scalar_one() == 0
