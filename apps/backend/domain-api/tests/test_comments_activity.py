"""Comments and activity (history) of the work items.

Comments: any project role reads; members and admins comment (not viewers); only the
author edits; the author or a project admin deletes. History: written by the API with
every change, read with the comments in one timeline.
"""

from dataclasses import dataclass

import pytest
from sqlalchemy import func, select

from conftest import Factory, World, auth

from app.modules.activity.models import TaskEvent
from app.modules.comments.models import Comment
from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import Task, TaskType
from app.modules.users.models import User


@dataclass
class Setup:
    """ATH of org_a: admin_a project admin, member_a project member, viewer viewer.
    Epic ATH-1 > task ATH-2; bug ATH-3."""

    project: Project
    viewer: User
    epic: Task
    task: Task
    bug: Task

    @property
    def url(self) -> str:
        return f"/projects/{self.project.project_id}"

    def task_url(self, task: Task) -> str:
        return f"{self.url}/tasks/{task.number}"


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    viewer = await factory.user("viewer@a.example.com")
    await factory.membership(viewer, world.org_a, MembershipRole.MEMBER)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(project, world.member_a, ProjectRole.MEMBER)
    await factory.project_member(project, viewer, ProjectRole.VIEWER)
    epic = await factory.task(project, "Epic", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(project, "Task", world.admin_a, parent=epic)
    bug = await factory.task(project, "Bug", world.admin_a, type=TaskType.BUG)
    return Setup(project, viewer, epic, task, bug)


async def activity(client, setup: Setup, number: int, user, world: World, **params) -> list[dict]:
    """Timeline of the task ``number`` as seen by ``user``, newest first."""
    response = await client.get(
        f"{setup.url}/tasks/{number}/activity", headers=auth(user, world.org_a), params=params
    )
    assert response.status_code == 200, response.text
    return response.json()["items"]


def history(items: list[dict]) -> list[tuple]:
    """(kind, field, from, to) of the events, oldest first."""
    return [
        (
            item["event"]["kind"],
            item["event"]["data"].get("field"),
            item["event"]["data"].get("from"),
            item["event"]["data"].get("to"),
        )
        for item in reversed(items)
        if item["type"] == "event"
    ]


# Comments


async def test_comment_on_tasks_and_projects(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(
        f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "  Primera línea\nSegunda  "}
    )
    assert response.status_code == 201
    comment = response.json()
    assert (comment["body"], comment["task_id"], comment["edited_at"]) == (
        "Primera línea\nSegunda",
        str(setup.task.task_id),
        None,
    )
    assert comment["author"]["email"] == "member@a.example.com"

    response = await client.post(f"{setup.url}/comments", headers=headers, json={"body": "Del proyecto"})
    assert (response.status_code, response.json()["task_id"]) == (201, None)

    # The project lists only its own comments; the task counts its own
    body = (await client.get(f"{setup.url}/comments", headers=headers)).json()
    assert [c["body"] for c in body["items"]] == ["Del proyecto"]
    task = (await client.get(setup.task_url(setup.task), headers=headers)).json()
    assert task["comment_count"] == 1
    epic = (await client.get(setup.task_url(setup.epic), headers=headers)).json()
    assert epic["comment_count"] == 0


@pytest.mark.parametrize("body", ["", "   ", "x" * 10_001])
async def test_comment_length(client, world: World, setup: Setup, body):
    response = await client.post(
        f"{setup.task_url(setup.task)}/comments", headers=auth(world.member_a, world.org_a), json={"body": body}
    )
    assert response.status_code == 422


async def test_comment_permissions(client, world: World, setup: Setup, factory: Factory, db):
    mine = Comment(
        organization_id=setup.project.organization_id,
        project_id=setup.project.project_id,
        task_id=setup.task.task_id,
        author_id=world.member_a.user_id,
        body="Mío",
    )
    theirs = Comment(
        organization_id=setup.project.organization_id,
        project_id=setup.project.project_id,
        task_id=setup.task.task_id,
        author_id=world.admin_a.user_id,
        body="Del admin",
    )
    db.add_all([mine, theirs])
    await db.commit()

    # Viewers read but do not comment
    headers = auth(setup.viewer, world.org_a)
    assert len(await activity(client, setup, setup.task.number, setup.viewer, world, only="comments")) == 2
    response = await client.post(f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "x"})
    assert response.status_code == 403
    assert (await client.post(f"{setup.url}/comments", headers=headers, json={"body": "x"})).status_code == 403

    # Only the author edits
    headers = auth(world.member_a, world.org_a)
    response = await client.patch(f"{setup.url}/comments/{mine.comment_id}", headers=headers, json={"body": "Editado"})
    assert (response.status_code, response.json()["body"]) == (200, "Editado")
    assert response.json()["edited_at"] is not None
    response = await client.patch(f"{setup.url}/comments/{theirs.comment_id}", headers=headers, json={"body": "x"})
    assert response.status_code == 403
    # Not even an admin edits someone else's comment
    response = await client.patch(
        f"{setup.url}/comments/{mine.comment_id}", headers=auth(world.admin_a, world.org_a), json={"body": "x"}
    )
    assert response.status_code == 403

    # The author or an admin deletes
    assert (await client.delete(f"{setup.url}/comments/{theirs.comment_id}", headers=headers)).status_code == 403
    headers = auth(world.admin_a, world.org_a)
    assert (await client.delete(f"{setup.url}/comments/{mine.comment_id}", headers=headers)).status_code == 204
    assert (await client.delete(f"{setup.url}/comments/{mine.comment_id}", headers=headers)).status_code == 404

    # Another organization does not see the project
    response = await client.get(f"{setup.url}/comments", headers=auth(world.admin_b, world.org_b))
    assert response.status_code == 404


async def test_unchanged_edit_keeps_edited_at(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    comment = (
        await client.post(f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "Igual"})
    ).json()
    response = await client.patch(f"{setup.url}/comments/{comment['comment_id']}", headers=headers, json={"body": " Igual "})
    assert response.json()["edited_at"] is None


async def test_comments_go_with_the_task_and_stay_with_the_author(client, world: World, setup: Setup, db):
    headers = auth(world.member_a, world.org_a)
    await client.post(f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "A"})
    await client.post(f"{setup.task_url(setup.bug)}/comments", headers=headers, json={"body": "B"})

    # The author leaves the project: its comments stay
    admin = auth(world.admin_a, world.org_a)
    assert (await client.delete(f"{setup.url}/members/{world.member_a.user_id}", headers=admin)).status_code == 204
    items = await activity(client, setup, setup.bug.number, world.admin_a, world, only="comments")
    assert items[0]["comment"]["author"]["email"] == "member@a.example.com"

    # Deleting a task deletes its comments and its history
    assert (await client.delete(setup.task_url(setup.bug), headers=admin)).status_code == 204
    assert (await db.execute(select(func.count()).select_from(Comment))).scalar_one() == 1
    count = await db.execute(
        select(func.count()).select_from(TaskEvent).where(TaskEvent.task_id == setup.bug.task_id)
    )
    assert count.scalar_one() == 0


# History


async def test_history_of_changes(client, world: World, setup: Setup, factory: Factory):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(
        f"{setup.url}/tasks", headers=headers, json={"title": "Nueva", "parent_number": setup.epic.number}
    )
    number = response.json()["number"]
    url = f"{setup.url}/tasks/{number}"
    done = await factory.status(setup.project, "Hecho")

    # A no-op edit records nothing
    await client.patch(url, headers=headers, json={"title": "Nueva"})
    response = await client.patch(
        url,
        headers=headers,
        json={
            "title": "Renombrada",
            "description": "Texto largo",
            "status_id": str(done.status_id),
            "priority": "urgent",
            "assignee_id": str(world.member_a.user_id),
            "due_date": "2026-12-31",
            "parent_number": None,
            "estimate_minutes": 90,
        },
    )
    assert response.status_code == 200

    todo = await factory.status(setup.project, "Por hacer")
    items = await activity(client, setup, number, world.member_a, world)
    events = history(items)
    assert events[0][0] == "created"
    assert sorted(events[1:], key=repr) == sorted(
        [
            ("field_changed", "title", "Nueva", "Renombrada"),
            ("field_changed", "description", None, None),
            (
                "field_changed",
                "status",
                {"status_id": str(todo.status_id), "name": "Por hacer", "category": "todo"},
                {"status_id": str(done.status_id), "name": "Hecho", "category": "done"},
            ),
            ("field_changed", "priority", "medium", "urgent"),
            ("field_changed", "assignee", None, {"user_id": str(world.member_a.user_id), "name": "Member"}),
            ("field_changed", "due_date", None, "2026-12-31"),
            ("field_changed", "parent", {"number": 1, "title": "Epic", "type": "epic"}, None),
            ("field_changed", "estimate", None, 90),
        ],
        key=repr,
    )
    assert all(item["event"]["actor"]["email"] == "member@a.example.com" for item in items)
    # The description stores no text
    description = next(i for i in items if i["event"]["data"].get("field") == "description")
    assert set(description["event"]["data"]) == {"field"}


async def test_bug_history(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    # Created through the API, with its bug details (the factory creates none)
    bug = (await client.post(f"{setup.url}/tasks", headers=headers, json={"type": "bug", "title": "B"})).json()
    await client.patch(
        f"{setup.url}/tasks/{bug['number']}",
        headers=headers,
        json={"bug": {"severity": "critical", "steps_to_reproduce": "1. Abrir", "environment": "Safari"}},
    )
    events = history(await activity(client, setup, bug["number"], world.member_a, world, only="history"))
    assert sorted(events, key=repr) == sorted(
        [
            ("created", None, None, None),
            ("bug_changed", "severity", "major", "critical"),
            ("bug_changed", "steps_to_reproduce", None, None),
            ("bug_changed", "environment", None, "Safari"),
        ],
        key=repr,
    )


async def test_bug_resolution_is_saved_with_the_status_and_recorded(
    client, world: World, setup: Setup, factory: Factory
):
    headers = auth(world.member_a, world.org_a)
    bug = (await client.post(f"{setup.url}/tasks", headers=headers, json={"type": "bug", "title": "B"})).json()
    assert bug["bug"]["resolution"] is None
    done = await factory.status(setup.project, "Hecho")
    # Closing the bug and documenting how, in one request
    response = await client.patch(
        f"{setup.url}/tasks/{bug['number']}",
        headers=headers,
        json={
            "status_id": str(done.status_id),
            "bug": {
                "resolution": "fixed",
                "root_cause": "  Caché sin invalidar  ",
                "resolution_summary": "Se invalida al guardar",
                "fixed_in_version": "2.3.1",
            },
        },
    )
    assert response.status_code == 200, response.text
    assert {
        key: response.json()["bug"][key]
        for key in ("resolution", "root_cause", "resolution_summary", "fixed_in_version")
    } == {
        "resolution": "fixed",
        "root_cause": "Caché sin invalidar",
        "resolution_summary": "Se invalida al guardar",
        "fixed_in_version": "2.3.1",
    }
    events = history(await activity(client, setup, bug["number"], world.member_a, world, only="history"))
    assert ("bug_changed", "resolution", None, "fixed") in events
    assert ("bug_changed", "root_cause", None, None) in events
    assert ("bug_changed", "fixed_in_version", None, "2.3.1") in events

    # null and blank clear them; invalid values are rejected
    cleared = await client.patch(
        f"{setup.url}/tasks/{bug['number']}",
        headers=headers,
        json={"bug": {"resolution": None, "root_cause": "   "}},
    )
    assert (cleared.json()["bug"]["resolution"], cleared.json()["bug"]["root_cause"]) == (None, None)
    invalid = await client.patch(
        f"{setup.url}/tasks/{bug['number']}", headers=headers, json={"bug": {"resolution": "magic"}}
    )
    assert invalid.status_code == 422


async def test_indirect_changes_are_recorded(client, world: World, setup: Setup, factory: Factory):
    admin = auth(world.admin_a, world.org_a)
    review = await factory.status(setup.project, "En revisión")
    done = await factory.status(setup.project, "Hecho")
    in_review = await factory.task(setup.project, "In review", world.admin_a, status="En revisión")
    assigned = await factory.task(setup.project, "Assigned", world.admin_a, assignee_id=world.member_a.user_id)

    # Deleting a status moves its tasks
    response = await client.delete(
        f"{setup.url}/workflow/statuses/{review.status_id}",
        headers=admin,
        params={"move_tasks_to": str(done.status_id)},
    )
    assert response.status_code == 204
    [event] = [i["event"] for i in await activity(client, setup, in_review.number, world.admin_a, world)]
    assert (event["data"]["from"]["name"], event["data"]["to"]["name"], event["data"]["reason"]) == (
        "En revisión",
        "Hecho",
        "status_deleted",
    )

    # Deleting an epic takes its tasks out of it
    assert (await client.delete(setup.task_url(setup.epic), headers=admin)).status_code == 204
    [event] = [i["event"] for i in await activity(client, setup, setup.task.number, world.admin_a, world)]
    assert (event["data"]["field"], event["data"]["to"], event["data"]["reason"]) == ("parent", None, "epic_deleted")

    # The assignee leaving the organization unassigns its tasks
    assert (await client.delete(f"/members/{world.member_a.user_id}", headers=admin)).status_code == 204
    [event] = [i["event"] for i in await activity(client, setup, assigned.number, world.admin_a, world)]
    assert (event["data"]["from"]["name"], event["data"]["to"], event["data"]["reason"]) == (
        "Member",
        None,
        "member_left",
    )
    assert event["actor"]["email"] == "admin@a.example.com"


async def test_leaving_the_project_is_recorded(client, world: World, setup: Setup, factory: Factory):
    assigned = await factory.task(setup.project, "Assigned", world.admin_a, assignee_id=setup.viewer.user_id)
    response = await client.delete(
        f"{setup.url}/members/{setup.viewer.user_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 204
    [event] = [i["event"] for i in await activity(client, setup, assigned.number, world.admin_a, world)]
    assert (event["data"]["field"], event["data"]["reason"]) == ("assignee", "member_left")


# Timeline


async def test_timeline_merges_and_filters(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    await client.post(f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "1"})
    await client.patch(setup.task_url(setup.task), headers=headers, json={"priority": "high"})
    await client.post(f"{setup.task_url(setup.task)}/comments", headers=headers, json={"body": "2"})

    items = await activity(client, setup, setup.task.number, world.member_a, world)
    assert [i["type"] for i in items] == ["comment", "event", "comment"]  # newest first
    assert items[0]["comment"]["body"] == "2"
    assert [i["type"] for i in await activity(client, setup, setup.task.number, world.member_a, world, only="history")] == ["event"]

    response = await client.get(
        f"{setup.task_url(setup.task)}/activity", headers=headers, params={"page_size": 2, "page": 2}
    )
    assert (response.json()["total"], len(response.json()["items"])) == (3, 1)
    assert (await client.get(f"{setup.url}/tasks/99/activity", headers=headers)).status_code == 404
