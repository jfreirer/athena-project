"""Tasks: epics, tasks and subtasks of a project, numbered per project (ATH-1, ATH-2...).

Reading: any project role. Creating/editing: project member or admin. Deleting:
project admin. Organization admins can do everything.
"""

import asyncio
import datetime
from dataclasses import dataclass

import pytest
from sqlalchemy import select

from conftest import Factory, World, auth

from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import Task, TaskType
from app.modules.users.models import User


@dataclass
class Setup:
    """Project ATH of org_a: admin_a is project admin, member_a project member,
    viewer a project viewer and stranger a "Miembro" of org_a outside the project."""

    project: Project
    viewer: User
    stranger: User

    @property
    def url(self) -> str:
        return f"/projects/{self.project.project_id}/tasks"


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    viewer = await factory.user("viewer@a.example.com")
    stranger = await factory.user("stranger@a.example.com")
    await factory.membership(viewer, world.org_a, MembershipRole.MEMBER)
    # a "Miembro" (contributor): it only sees the projects it belongs to
    await factory.membership(stranger, world.org_a, MembershipRole.CONTRIBUTOR)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(project, world.member_a, ProjectRole.MEMBER)
    await factory.project_member(project, viewer, ProjectRole.VIEWER)
    return Setup(project, viewer, stranger)


async def create(client, setup: Setup, user: User, world: World, **body):
    return await client.post(setup.url, headers=auth(user, world.org_a), json=body)


# Numbering and hierarchy


async def test_epic_task_and_subtask_share_the_project_numbering(client, world: World, setup: Setup, db):
    before = setup.project.updated_at
    epic = (await create(client, setup, world.member_a, world, type="epic", title=" Onboarding ")).json()
    task = (await create(client, setup, world.member_a, world, title="Sign up", parent_number=1)).json()
    response = await create(
        client, setup, world.member_a, world, type="subtask", title="Form", parent_number=2
    )
    assert response.status_code == 201
    subtask = response.json()

    assert [(t["identifier"], t["type"]) for t in (epic, task, subtask)] == [
        ("ATH-1", "epic"),
        ("ATH-2", "task"),
        ("ATH-3", "subtask"),
    ]
    assert epic["title"] == "Onboarding"
    assert (task["status"]["name"], task["status"]["category"]) == ("Por hacer", "todo")
    assert (task["priority"], task["assignee"], task["bug"]) == ("medium", None, None)
    assert task["parent"]["identifier"] == "ATH-1"
    assert subtask["parent"] == {
        "task_id": task["task_id"],
        "number": 2,
        "identifier": "ATH-2",
        "type": "task",
        "title": "Sign up",
        "status": task["status"],
    }
    assert task["created_by"] == str(world.member_a.user_id)

    # Handing out numbers does not count as editing the project
    await db.refresh(setup.project)
    assert (setup.project.task_counter, setup.project.updated_at) == (3, before)


@pytest.mark.parametrize(
    "body, detail",
    [
        ({"type": "epic", "parent_number": 1}, "An epic cannot have a parent"),
        ({"type": "subtask"}, "A subtask must belong to a task or a bug"),
        ({"type": "subtask", "parent_number": 1}, "The parent of a subtask must be a task or a bug"),
        ({"type": "task", "parent_number": 2}, "The parent of a task must be an epic"),
        ({"type": "task", "parent_number": 99}, "ATH-99 does not exist in this project"),
    ],
)
async def test_hierarchy_rules(client, world: World, setup: Setup, factory: Factory, body, detail):
    await factory.task(setup.project, "Epic", world.admin_a, type=TaskType.EPIC)
    await factory.task(setup.project, "Task", world.admin_a)
    response = await create(client, setup, world.member_a, world, title="New", **body)
    assert response.status_code == 422
    assert response.json()["detail"] == detail


async def test_parent_must_be_in_the_same_project(client, world: World, setup: Setup, factory: Factory):
    other = await factory.project(world.org_a, "WEB", "Website", world.admin_a)
    await factory.task(other, "Foreign epic", world.admin_a, type=TaskType.EPIC)
    response = await create(client, setup, world.member_a, world, title="Task", parent_number=1)
    assert response.status_code == 422


async def test_concurrent_creations_get_distinct_numbers(client, world: World, setup: Setup):
    responses = await asyncio.gather(
        *(create(client, setup, world.member_a, world, title=f"Task {i}") for i in range(6))
    )
    assert all(response.status_code == 201 for response in responses)
    assert sorted(response.json()["number"] for response in responses) == [1, 2, 3, 4, 5, 6]


async def test_numbers_are_not_reused(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "First", world.admin_a)
    headers = auth(world.admin_a, world.org_a)
    assert (await client.delete(f"{setup.url}/{task.number}", headers=headers)).status_code == 204
    response = await create(client, setup, world.member_a, world, title="Second")
    assert response.json()["identifier"] == "ATH-2"


# Permissions


async def test_roles(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "Task", world.admin_a)
    url = f"{setup.url}/{task.number}"

    # Viewer: reads only
    headers = auth(setup.viewer, world.org_a)
    assert (await client.get(setup.url, headers=headers)).json()["total"] == 1
    assert (await client.get(url, headers=headers)).status_code == 200
    assert (await create(client, setup, setup.viewer, world, title="X")).status_code == 403
    assert (await client.patch(url, headers=headers, json={"title": "X"})).status_code == 403

    # Member: creates and edits, does not delete
    headers = auth(world.member_a, world.org_a)
    done = await factory.status(setup.project, "Hecho")
    response = await client.patch(url, headers=headers, json={"status_id": str(done.status_id)})
    assert response.status_code == 200
    assert (await client.delete(url, headers=headers)).status_code == 403

    # Organization admin without project role (superadmin here): everything
    headers = auth(world.superadmin, world.org_a)
    assert (await client.patch(url, headers=headers, json={"title": "Renamed"})).status_code == 200
    assert (await client.delete(url, headers=headers)).status_code == 204


async def test_outsiders_do_not_see_the_tasks(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "Task", world.admin_a)
    url = f"{setup.url}/{task.number}"
    # "Miembro" of the organization, not of the project
    assert (await client.get(url, headers=auth(setup.stranger, world.org_a))).status_code == 404
    assert (await client.get(setup.url, headers=auth(setup.stranger, world.org_a))).status_code == 404
    # Another organization
    assert (await client.get(url, headers=auth(world.admin_b, world.org_b))).status_code == 404
    assert (await client.get(url, headers=auth(world.admin_b, world.org_a))).status_code == 403


async def test_a_project_manager_reads_the_tasks_of_a_project_it_does_not_belong_to(
    client, world: World, setup: Setup, factory: Factory
):
    task = await factory.task(setup.project, "Task", world.admin_a)
    manager = await factory.user("manager@a.example.com")
    await factory.membership(manager, world.org_a, MembershipRole.MEMBER)
    headers = auth(manager, world.org_a)
    url = f"{setup.url}/{task.number}"
    assert (await client.get(url, headers=headers)).status_code == 200
    assert (await client.get(setup.url, headers=headers)).status_code == 200
    # it reads, but it does not write where it has no role
    assert (await client.patch(url, headers=headers, json={"title": "X"})).status_code == 403
    assert (await client.delete(url, headers=headers)).status_code == 403


async def test_unknown_task_is_404(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    assert (await client.get(f"{setup.url}/7", headers=headers)).status_code == 404
    assert (await client.patch(f"{setup.url}/7", headers=headers, json={"title": "X"})).status_code == 404
    assert (await client.get(f"{setup.url}/0", headers=headers)).status_code == 422


# Assignee


async def test_assignee_must_be_a_project_member(client, world: World, setup: Setup):
    response = await create(
        client, setup, world.member_a, world, title="Task", assignee_id=str(setup.stranger.user_id)
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "The assignee must be a member of the project"

    response = await create(
        client, setup, world.member_a, world, title="Task", assignee_id=str(setup.viewer.user_id)
    )
    assert response.status_code == 201
    assert response.json()["assignee"] == {
        "user_id": str(setup.viewer.user_id),
        "email": "viewer@a.example.com",
        "full_name": "Viewer",
    }


async def test_leaving_the_project_or_organization_unassigns(client, world: World, setup: Setup, factory: Factory):
    by_viewer = await factory.task(setup.project, "A", world.admin_a, assignee_id=setup.viewer.user_id)
    by_member = await factory.task(setup.project, "B", world.admin_a, assignee_id=world.member_a.user_id)
    headers = auth(world.admin_a, world.org_a)
    project_url = f"/projects/{setup.project.project_id}"

    response = await client.delete(f"{project_url}/members/{setup.viewer.user_id}", headers=headers)
    assert response.status_code == 204
    response = await client.delete(f"/members/{world.member_a.user_id}", headers=headers)
    assert response.status_code == 204

    for task in (by_viewer, by_member):
        body = (await client.get(f"{setup.url}/{task.number}", headers=headers)).json()
        assert body["assignee"] is None


# Updates


async def test_move_tasks_between_epics(client, world: World, setup: Setup, factory: Factory):
    await factory.task(setup.project, "Epic 1", world.admin_a, type=TaskType.EPIC)
    await factory.task(setup.project, "Epic 2", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(setup.project, "Task", world.admin_a)
    url = f"{setup.url}/{task.number}"
    headers = auth(world.member_a, world.org_a)

    response = await client.patch(url, headers=headers, json={"parent_number": 2})
    assert response.json()["parent"]["identifier"] == "ATH-2"
    response = await client.patch(url, headers=headers, json={"parent_number": None})
    assert response.json()["parent"] is None
    response = await client.patch(url, headers=headers, json={"parent_number": 3})
    assert response.status_code == 422


async def test_subtask_cannot_lose_its_parent(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "Task", world.admin_a)
    other = await factory.task(setup.project, "Other", world.admin_a)
    subtask = await factory.task(setup.project, "Sub", world.admin_a, type=TaskType.SUBTASK, parent=task)
    url = f"{setup.url}/{subtask.number}"
    headers = auth(world.member_a, world.org_a)

    assert (await client.patch(url, headers=headers, json={"parent_number": None})).status_code == 422
    response = await client.patch(url, headers=headers, json={"parent_number": other.number})
    assert response.json()["parent"]["title"] == "Other"


async def test_update_fields_and_audit(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "Task", world.admin_a, description="Old")
    url = f"{setup.url}/{task.number}"
    headers = auth(world.member_a, world.org_a)
    review = await factory.status(setup.project, "En revisión")

    # No-op: audit untouched. type is not editable (ignored)
    response = await client.patch(url, headers=headers, json={"title": "Task", "type": "epic"})
    assert (response.json()["updated_by"], response.json()["type"]) == (str(world.admin_a.user_id), "task")

    response = await client.patch(
        url,
        headers=headers,
        json={
            "title": " New title ",
            "description": " ",
            "status_id": str(review.status_id),
            "priority": "urgent",
            "due_date": "2026-12-31",
            "assignee_id": str(world.member_a.user_id),
        },
    )
    body = response.json()
    assert (body["title"], body["description"], body["status"]["name"], body["priority"], body["due_date"]) == (
        "New title",
        None,
        "En revisión",
        "urgent",
        "2026-12-31",
    )
    assert body["assignee"]["user_id"] == str(world.member_a.user_id)
    assert body["updated_by"] == str(world.member_a.user_id)

    for field in ("title", "status_id", "priority", "bug"):
        assert (await client.patch(url, headers=headers, json={field: None})).status_code == 422
    response = await client.patch(url, headers=headers, json={"assignee_id": None, "due_date": None})
    assert (response.json()["assignee"], response.json()["due_date"]) == (None, None)


# Deletion


async def test_deleting_a_task_deletes_its_subtasks(client, world: World, setup: Setup, factory: Factory, db):
    task = await factory.task(setup.project, "Task", world.admin_a)
    await factory.task(setup.project, "Sub", world.admin_a, type=TaskType.SUBTASK, parent=task)
    response = await client.delete(f"{setup.url}/{task.number}", headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 204
    assert (await db.execute(select(Task))).scalars().all() == []


async def test_deleting_an_epic_keeps_its_tasks(client, world: World, setup: Setup, factory: Factory):
    epic = await factory.task(setup.project, "Epic", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(setup.project, "Task", world.admin_a, parent=epic)
    await factory.task(setup.project, "Sub", world.admin_a, type=TaskType.SUBTASK, parent=task)
    headers = auth(world.admin_a, world.org_a)

    assert (await client.delete(f"{setup.url}/{epic.number}", headers=headers)).status_code == 204
    body = (await client.get(setup.url, headers=headers)).json()
    assert [(t["identifier"], t["parent"] and t["parent"]["identifier"]) for t in body["items"]] == [
        ("ATH-2", None),
        ("ATH-3", "ATH-2"),
    ]
    assert body["items"][0]["updated_by"] == str(world.admin_a.user_id)


async def test_deleting_the_project_deletes_its_tasks(client, world: World, setup: Setup, factory: Factory, db):
    epic = await factory.task(setup.project, "Epic", world.admin_a, type=TaskType.EPIC)
    await factory.task(setup.project, "Task", world.admin_a, parent=epic, assignee_id=world.member_a.user_id)
    response = await client.delete(
        f"/projects/{setup.project.project_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 204
    assert (await db.execute(select(Task))).scalars().all() == []


# Listing


async def test_list_filters_and_child_progress(client, world: World, setup: Setup, factory: Factory):
    epic = await factory.task(setup.project, "Checkout epic", world.admin_a, type=TaskType.EPIC)
    pay = await factory.task(
        setup.project, "Pay with card", world.admin_a, parent=epic, status="Hecho"
    )
    await factory.task(
        setup.project, "Refund_100%", world.admin_a, parent=epic, assignee_id=world.member_a.user_id
    )
    await factory.task(setup.project, "Receipt", world.admin_a, type=TaskType.SUBTASK, parent=pay)
    headers = auth(setup.viewer, world.org_a)

    async def identifiers(**params):
        body = (await client.get(setup.url, headers=headers, params=params)).json()
        return [t["identifier"] for t in body["items"]]

    assert await identifiers() == ["ATH-1", "ATH-2", "ATH-3", "ATH-4"]
    assert await identifiers(type=["epic", "subtask"]) == ["ATH-1", "ATH-4"]
    done = await factory.status(setup.project, "Hecho")
    review = await factory.status(setup.project, "En revisión")
    assert await identifiers(status_id=[str(done.status_id), str(review.status_id)]) == ["ATH-2"]
    assert await identifiers(status_category=["todo", "in_progress"]) == ["ATH-1", "ATH-3", "ATH-4"]
    assert await identifiers(parent=1) == ["ATH-2", "ATH-3"]
    assert await identifiers(assignee_id=str(world.member_a.user_id)) == ["ATH-3"]
    assert await identifiers(unassigned="true") == ["ATH-1", "ATH-2", "ATH-4"]
    assert await identifiers(without_parent="true") == ["ATH-1"]
    assert await identifiers(type="task", without_parent="true") == []
    assert await identifiers(search="CARD") == ["ATH-2"]
    assert await identifiers(search="_100%") == ["ATH-3"]
    assert await identifiers(search="d%") == []  # wildcards are literal
    assert await identifiers(search="ath-4") == ["ATH-4"]
    assert await identifiers(search="#3") == ["ATH-3"]

    body = (await client.get(setup.url, headers=headers, params={"page_size": 3, "page": 2})).json()
    assert (body["total"], body["pages"], [t["number"] for t in body["items"]]) == (4, 2, [4])

    epic_read = (await client.get(f"{setup.url}/1", headers=headers)).json()
    assert (epic_read["child_count"], epic_read["done_child_count"]) == (2, 1)
    pay_read = (await client.get(f"{setup.url}/2", headers=headers)).json()
    assert (pay_read["child_count"], pay_read["done_child_count"]) == (1, 0)


async def test_list_sorting(client, world: World, setup: Setup, factory: Factory):
    await factory.task(setup.project, "beta", world.admin_a, priority="low", status="Hecho")
    await factory.task(
        setup.project,
        "Alpha",
        world.admin_a,
        priority="urgent",
        assignee_id=world.member_a.user_id,
        due_date=datetime.date(2026, 12, 1),
    )
    await factory.task(
        setup.project,
        "gamma",
        world.admin_a,
        type=TaskType.EPIC,
        status="En curso",
        assignee_id=world.admin_a.user_id,
        due_date=datetime.date(2026, 11, 1),
    )
    headers = auth(world.member_a, world.org_a)

    async def numbers(**params):
        body = (await client.get(setup.url, headers=headers, params=params)).json()
        return [t["number"] for t in body["items"]]

    assert await numbers() == [1, 2, 3]
    assert await numbers(order="desc") == [3, 2, 1]
    assert await numbers(sort="title") == [2, 1, 3]  # case-insensitive
    assert await numbers(sort="type") == [3, 1, 2]  # epic first; ties by number
    assert await numbers(sort="status") == [2, 3, 1]  # workflow order
    assert await numbers(sort="priority", order="desc") == [2, 3, 1]  # urgent, medium, low
    assert await numbers(sort="assignee") == [3, 2, 1]  # Admin, Member, unassigned last
    assert await numbers(sort="assignee", order="desc") == [2, 3, 1]  # unassigned still last
    assert await numbers(sort="due_date") == [3, 2, 1]  # no date last
    response = await client.get(setup.url, headers=headers, params={"sort": "nope"})
    assert response.status_code == 422
