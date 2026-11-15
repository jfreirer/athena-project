"""Home page: the work, projects and activity of the current user in the active organization.

Everything is about the user making the request: tasks assigned to them, projects they
belong to, time they logged. Activity is the exception: it covers the projects they can see
(all of them for organization admins).
"""

from dataclasses import dataclass
from datetime import date

import pytest

from conftest import Factory, World, auth

from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import TaskType
from app.modules.users.models import User

# A Wednesday: the week goes from Monday 12 to Sunday 18
TODAY = "2026-10-14"


@dataclass
class Setup:
    """member_a is a member of ATH and WEB (not of SEC), all in org_a; admin_a is only an
    admin of the organization, plus ATH's project admin.

    member_a's tasks: ATH-1 overdue, ATH-2 in progress (due Friday), ATH-3 without due date,
    ATH-4 done (past due), WEB-1 due today. ATH-5 belongs to admin_a (and is overdue)."""

    ath: Project
    web: Project
    sec: Project
    teammate: User


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    ath = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    web = await factory.project(world.org_a, "WEB", "Website", world.admin_a)
    sec = await factory.project(world.org_a, "SEC", "Security", world.admin_a)
    teammate = await factory.user("teammate@a.example.com")
    await factory.membership(teammate, world.org_a, MembershipRole.MEMBER)
    for project in (ath, web, sec):
        await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(ath, world.member_a, ProjectRole.MEMBER)
    await factory.project_member(ath, teammate, ProjectRole.MEMBER)
    await factory.project_member(web, world.member_a, ProjectRole.VIEWER)

    me = world.member_a.user_id
    await factory.task(ath, "Overdue", world.admin_a, assignee_id=me, due_date=date(2026, 10, 10))
    await factory.task(
        ath, "Doing", world.admin_a, status="En curso", assignee_id=me, due_date=date(2026, 10, 16)
    )
    await factory.task(ath, "Someday", world.admin_a, assignee_id=me)
    await factory.task(
        ath, "Finished", world.admin_a, status="Hecho", assignee_id=me, due_date=date(2026, 10, 1)
    )
    await factory.task(
        ath, "Not mine", world.admin_a, assignee_id=world.admin_a.user_id, due_date=date(2026, 10, 1)
    )
    await factory.task(web, "Due today", world.admin_a, assignee_id=me, due_date=date(2026, 10, 14))
    return Setup(ath, web, sec, teammate)


async def get(client, path: str, user: User, world: World, **params):
    return await client.get(
        f"/home{path}", headers=auth(user, world.org_a), params={"today": TODAY, **params}
    )


# Summary


async def test_summary(client, world: World, setup: Setup, factory: Factory):
    ath_task = await factory.task(setup.ath, "Logged", world.admin_a)
    for minutes, day in [
        (60, date(2026, 10, 13)),
        (30, date(2026, 10, 12)),
        (120, date(2026, 10, 6)),
        (45, date(2026, 9, 20)),  # two weeks ago: counts for neither
    ]:
        await factory.time_entry(ath_task, world.member_a, minutes, day)
    # Somebody else's time is not mine
    await factory.time_entry(ath_task, world.admin_a, 500, date(2026, 10, 13))

    response = await get(client, "/summary", world.member_a, world)
    assert response.status_code == 200
    assert response.json() == {
        "open_tasks": 4,
        "in_progress_tasks": 1,
        "overdue_tasks": 1,
        "upcoming_tasks": 2,
        "projects": 2,
        "logged_minutes_week": 90,
        "logged_minutes_prev_week": 120,
        "week_start": "2026-10-12",
    }


async def test_summary_of_a_user_without_work(client, world: World, setup: Setup):
    response = await get(client, "/summary", setup.teammate, world)
    assert response.json() == {
        "open_tasks": 0,
        "in_progress_tasks": 0,
        "overdue_tasks": 0,
        "upcoming_tasks": 0,
        "projects": 1,
        "logged_minutes_week": 0,
        "logged_minutes_prev_week": 0,
        "week_start": "2026-10-12",
    }


async def test_summary_without_today_uses_the_server_day(client, world: World, setup: Setup):
    response = await client.get("/home/summary", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 200
    assert date.fromisoformat(response.json()["week_start"]).weekday() == 0


# Tasks


async def identifiers(client, world: World, user: User = None, **params) -> list[str]:
    response = await get(client, "/tasks", user or world.member_a, world, **params)
    assert response.status_code == 200, response.text
    return [task["identifier"] for task in response.json()["items"]]


async def test_my_tasks_are_the_unfinished_ones_closest_due_date_first(
    client, world: World, setup: Setup
):
    # Overdue, due today, due Friday, and the one without due date last
    assert await identifiers(client, world) == ["ATH-1", "WEB-1", "ATH-2", "ATH-3"]


async def test_my_tasks_filters(client, world: World, setup: Setup):
    assert await identifiers(client, world, due="overdue") == ["ATH-1"]
    assert await identifiers(client, world, due="upcoming") == ["WEB-1", "ATH-2"]
    assert await identifiers(client, world, status_category="in_progress") == ["ATH-2"]
    assert await identifiers(client, world, status_category="done") == ["ATH-4"]
    assert await identifiers(client, world, status_category=["todo", "done"]) == [
        "ATH-4",
        "ATH-1",
        "WEB-1",
        "ATH-3",
    ]
    # A due filter only looks at unfinished tasks, whatever the categories
    assert await identifiers(client, world, due="overdue", status_category="done") == ["ATH-1"]


async def test_my_tasks_carry_their_project_and_my_role(client, world: World, setup: Setup):
    response = await get(client, "/tasks", world.member_a, world, due="upcoming")
    body = response.json()
    assert body["total"] == 2
    web, ath = body["items"]
    assert (web["project"], web["project_role"]) == (
        {"project_id": str(setup.web.project_id), "key": "WEB", "name": "Website"},
        "viewer",
    )
    assert (ath["project"]["key"], ath["project_role"]) == ("ATH", "member")
    # Same shape as the tasks of a project
    assert (ath["title"], ath["status"]["category"], ath["due_date"]) == (
        "Doing",
        "in_progress",
        "2026-10-16",
    )
    assert ath["assignee"]["user_id"] == str(world.member_a.user_id)


async def test_my_tasks_are_paginated(client, world: World, setup: Setup):
    response = await get(client, "/tasks", world.member_a, world, page=2, page_size=3)
    body = response.json()
    assert (body["total"], body["pages"]) == (4, 2)
    assert [task["identifier"] for task in body["items"]] == ["ATH-3"]


async def test_an_admin_only_sees_the_tasks_assigned_to_them(client, world: World, setup: Setup):
    assert await identifiers(client, world, user=world.admin_a) == ["ATH-5"]


async def test_tasks_of_other_organizations_are_not_mine(client, world: World, factory: Factory):
    web = await factory.project(world.org_b, "WEB", "Website", world.admin_b)
    await factory.project_member(web, world.admin_b, ProjectRole.ADMIN)
    await factory.task(web, "Foreign", world.admin_b, assignee_id=world.admin_b.user_id)
    # The same user, in another organization, has none
    await factory.membership(world.admin_b, world.org_a, MembershipRole.MEMBER)
    assert await identifiers(client, world, user=world.admin_b) == []


# Projects


async def test_my_projects_with_their_progress(client, world: World, setup: Setup, factory: Factory):
    # ATH has two tasks and a bug that count towards progress: one of them done
    await factory.task(setup.ath, "Bug", world.admin_a, type=TaskType.BUG, status="Hecho")
    response = await get(client, "/projects", world.member_a, world)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    # Where I have the most work first (ATH: 3 unfinished, WEB: 1)
    ath, web = body["items"]
    assert ath == {
        "project_id": str(setup.ath.project_id),
        "key": "ATH",
        "name": "Athena",
        "description": None,
        "role": "member",
        "member_count": 3,
        "total_tasks": 6,
        "done_tasks": 2,
        "my_open_tasks": 3,
    }
    assert (web["key"], web["role"], web["total_tasks"], web["my_open_tasks"]) == ("WEB", "viewer", 1, 1)


async def test_epics_and_subtasks_do_not_count_towards_progress(
    client, world: World, setup: Setup, factory: Factory
):
    epic = await factory.task(setup.web, "Epic", world.admin_a, type=TaskType.EPIC, status="Hecho")
    task = await factory.task(setup.web, "Task", world.admin_a, parent=epic, status="Hecho")
    await factory.task(setup.web, "Sub", world.admin_a, type=TaskType.SUBTASK, parent=task, status="Hecho")
    response = await get(client, "/projects", world.member_a, world)
    web = next(p for p in response.json()["items"] if p["key"] == "WEB")
    assert (web["total_tasks"], web["done_tasks"]) == (2, 1)


async def test_an_organization_admin_only_lists_projects_they_belong_to(
    client, world: World, setup: Setup, factory: Factory
):
    await factory.membership(world.superadmin, world.org_a, MembershipRole.ADMIN)
    response = await get(client, "/projects", world.superadmin, world)
    assert response.json()["items"] == []
    response = await get(client, "/projects", world.admin_a, world)
    assert sorted(p["key"] for p in response.json()["items"]) == ["ATH", "SEC", "WEB"]


# Activity


async def test_activity_of_my_projects_newest_first(
    client, world: World, setup: Setup, factory: Factory
):
    headers = auth(world.member_a, world.org_a)
    task_url = f"/projects/{setup.ath.project_id}/tasks/1"
    await client.post(f"{task_url}/comments", headers=headers, json={"body": "On it"})
    await client.post(
        f"/projects/{setup.ath.project_id}/comments", headers=headers, json={"body": "Hello"}
    )
    await client.patch(task_url, headers=headers, json={"priority": "high"})

    response = await get(client, "/activity", world.member_a, world, page_size=3)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    edit, project_comment, task_comment = body["items"]
    assert edit["type"] == "event"
    assert (edit["event"]["data"]["field"], edit["event"]["data"]["to"]) == ("priority", "high")
    assert (edit["task"]["identifier"], edit["project"]["key"]) == ("ATH-1", "ATH")
    assert edit["event"]["actor"]["email"] == "member@a.example.com"
    assert (project_comment["type"], project_comment["task"]) == ("comment", None)
    assert project_comment["comment"]["body"] == "Hello"
    assert task_comment["task"]["title"] == "Overdue"
    assert task_comment["comment"]["author"]["email"] == "member@a.example.com"


async def test_the_activity_only_covers_the_user_projects_except_for_admins(
    client, world: World, setup: Setup, factory: Factory
):
    # SEC has activity but neither member_a (Project Manager) nor the "Miembro" are part of it
    headers = auth(world.admin_a, world.org_a)
    for project in (setup.ath, setup.web, setup.sec):
        response = await client.post(
            f"/projects/{project.project_id}/comments", headers=headers, json={"body": "Hi"}
        )
        assert response.status_code == 201

    miembro = await factory.user("miembro@a.example.com")
    await factory.membership(miembro, world.org_a, MembershipRole.CONTRIBUTOR)
    await factory.project_member(setup.ath, miembro, ProjectRole.MEMBER)
    await factory.project_member(setup.web, miembro, ProjectRole.MEMBER)
    for user in (miembro, world.member_a):
        body = (await get(client, "/activity", user, world, page_size=100)).json()
        assert {item["project"]["key"] for item in body["items"]} == {"ATH", "WEB"}

    # Only organization admins see every project of the organization
    admin = (await get(client, "/activity", world.admin_a, world, page_size=100)).json()
    assert {item["project"]["key"] for item in admin["items"]} == {"ATH", "WEB", "SEC"}


async def test_no_activity(client, world: World):
    body = (await get(client, "/activity", world.member_a, world)).json()
    assert (body["items"], body["total"], body["pages"]) == ([], 0, 1)


# Access


@pytest.mark.parametrize("path", ["/summary", "/tasks", "/projects", "/activity"])
async def test_requires_being_a_member_of_the_active_organization(client, world: World, path):
    response = await client.get(f"/home{path}", headers=auth(world.outsider, world.org_a))
    assert response.status_code == 403
    response = await client.get(f"/home{path}", headers=auth(world.member_a))
    assert response.status_code == 400
    response = await client.get(f"/home{path}")
    assert response.status_code == 401
