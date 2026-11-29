"""Analysis of a project in a period: the flow of tasks and bugs, estimates against the time they
took, and the backlog. Any project role reads it."""

import datetime
from dataclasses import dataclass

import pytest

from conftest import Factory, World, auth

from app.modules.activity.models import TaskEvent, TaskEventKind
from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import Task, TaskType


@dataclass
class Setup:
    project: Project
    viewer: object
    done: Task
    open: Task
    bug: Task
    old: Task

    @property
    def url(self) -> str:
        return f"/projects/{self.project.project_id}"


def at(day: int, hour: int = 10, month: int = 10) -> datetime.datetime:
    return datetime.datetime(2026, month, day, hour, tzinfo=datetime.UTC)


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    viewer = await factory.user("viewer@a.example.com")
    await factory.membership(viewer, world.org_a, MembershipRole.MEMBER)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(project, world.member_a, ProjectRole.MEMBER)
    await factory.project_member(project, viewer, ProjectRole.VIEWER)

    done = await factory.task(
        project, "Hecha", world.admin_a, status="Hecho", estimate_minutes=120,
        description="Texto", created_at=at(5),
    )
    open_task = await factory.task(
        project, "Abierta", world.admin_a, status="En curso", due_date=datetime.date(2026, 10, 10),
        created_at=at(12),
    )
    bug = await factory.task(
        project, "Bug", world.admin_a, type=TaskType.BUG, estimate_minutes=60, description="  ",
        created_at=at(6),
    )
    old = await factory.task(project, "Antigua", world.admin_a, created_at=at(1, month=8))

    for task, created in ((done, at(5)), (open_task, at(12)), (bug, at(6)), (old, at(1, month=8))):
        await factory._save(
            TaskEvent(
                organization_id=task.organization_id,
                project_id=project.project_id,
                task_id=task.task_id,
                actor_id=world.admin_a.user_id,
                kind=TaskEventKind.CREATED,
                data={"type": task.type.value, "title": task.title},
                created_at=created,
            )
        )
    await factory._save(
        TaskEvent(
            organization_id=done.organization_id,
            project_id=project.project_id,
            task_id=done.task_id,
            actor_id=world.admin_a.user_id,
            kind=TaskEventKind.FIELD_CHANGED,
            data={
                "field": "status",
                "from": {"status_id": "in_progress", "name": "En curso", "category": "in_progress"},
                "to": {"status_id": "done", "name": "Hecho", "category": "done"},
            },
            created_at=at(7),
        )
    )
    await factory.time_entry(done, world.member_a, 150, datetime.date(2026, 10, 6))
    return Setup(project, viewer, done, open_task, bug, old)


async def test_flow_estimates_and_backlog_of_the_period(client, world: World, setup: Setup):
    response = await client.get(
        f"{setup.url}/analysis",
        headers=auth(setup.viewer, world.org_a),
        params={"from": "2026-10-01", "to": "2026-10-18"},
    )
    assert response.status_code == 200, response.text
    body = response.json()

    assert [(w["week_start"], w["created"], w["completed"]) for w in body["flow"]["by_week"]] == [
        ("2026-09-28", 0, 0),
        ("2026-10-05", 2, 1),
        ("2026-10-12", 1, 0),
    ]
    assert (body["flow"]["created_total"], body["flow"]["completed_total"]) == (3, 1)

    assert body["estimates"]["points"] == [
        {"key": "ATH-1", "title": "Hecha", "estimate_minutes": 120, "actual_minutes": 150}
    ]

    backlog = body["backlog"]
    assert [(s["status"], s["count"]) for s in backlog["by_status"]] == [
        ("todo", 1),
        ("in_progress", 1),
        ("in_review", 0),
        ("done", 1),
    ]
    assert [s["name"] for s in backlog["by_status"]] == ["Por hacer", "En curso", "En revisión", "Hecho"]
    assert (backlog["total"], backlog["overdue"], backlog["without_estimate"], backlog["without_description"]) == (
        3,
        1,
        1,
        2,
    )


async def test_an_open_period_starts_at_the_first_week_with_data(client, world: World, setup: Setup):
    body = (
        await client.get(f"{setup.url}/analysis", headers=auth(setup.viewer, world.org_a))
    ).json()
    assert body["flow"]["by_week"][0]["week_start"] == "2026-07-27"
    assert body["backlog"]["total"] == 4


async def test_an_inverted_period_is_rejected(client, world: World, setup: Setup):
    response = await client.get(
        f"{setup.url}/analysis",
        headers=auth(setup.viewer, world.org_a),
        params={"from": "2026-10-10", "to": "2026-10-01"},
    )
    assert response.status_code == 422
