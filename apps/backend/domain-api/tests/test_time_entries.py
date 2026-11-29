"""Time tracking: entries on tasks, bugs and subtasks, estimates and the project report.

Reading: any project role. Logging: project member or admin (always as themselves).
Changing or deleting an entry: its author or a project admin.
"""

import datetime
from dataclasses import dataclass

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from conftest import Factory, World, auth

from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.tasks.models import Task, TaskType
from app.modules.time_entries.models import TimeEntry
from app.modules.users.models import User


@dataclass
class Setup:
    """ATH of org_a: admin_a project admin, member_a project member, viewer viewer.
    Epic ATH-1 > task ATH-2 > subtask ATH-3; bug ATH-4 outside any epic."""

    project: Project
    viewer: User
    epic: Task
    task: Task
    subtask: Task
    bug: Task

    @property
    def url(self) -> str:
        return f"/projects/{self.project.project_id}"

    def time_url(self, task: Task) -> str:
        return f"{self.url}/tasks/{task.number}/time"


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    viewer = await factory.user("viewer@a.example.com")
    await factory.membership(viewer, world.org_a, MembershipRole.MEMBER)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(project, world.member_a, ProjectRole.MEMBER)
    await factory.project_member(project, viewer, ProjectRole.VIEWER)
    epic = await factory.task(project, "Epic", world.admin_a, type=TaskType.EPIC)
    task = await factory.task(project, "Task", world.admin_a, parent=epic, estimate_minutes=480)
    subtask = await factory.task(project, "Sub", world.admin_a, type=TaskType.SUBTASK, parent=task)
    bug = await factory.task(project, "Bug", world.admin_a, type=TaskType.BUG, estimate_minutes=60)
    return Setup(project, viewer, epic, task, subtask, bug)


def entry(minutes: int, day: str = "2026-10-01", comment: str | None = None) -> dict:
    return {"work_date": day, "minutes": minutes, "comment": comment}


# Logging


async def test_log_time_on_tasks_bugs_and_subtasks(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(setup.time_url(setup.task), headers=headers, json=entry(90, comment=" API "))
    assert response.status_code == 201
    body = response.json()
    assert (body["minutes"], body["comment"], body["work_date"]) == (90, "API", "2026-10-01")
    assert body["user"]["user_id"] == str(world.member_a.user_id)
    assert body["task"]["identifier"] == "ATH-2"

    for task in (setup.subtask, setup.bug):
        response = await client.post(setup.time_url(task), headers=headers, json=entry(30))
        assert response.status_code == 201


async def test_epics_take_no_time(client, world: World, setup: Setup, db):
    response = await client.post(
        setup.time_url(setup.epic), headers=auth(world.member_a, world.org_a), json=entry(30)
    )
    assert response.status_code == 422
    # The database rejects it too
    db.add(
        TimeEntry(
            organization_id=setup.epic.organization_id,
            project_id=setup.epic.project_id,
            task_id=setup.epic.task_id,
            task_type="epic",
            user_id=world.member_a.user_id,
            work_date=datetime.date(2026, 10, 1),
            minutes=30,
        )
    )
    with pytest.raises(IntegrityError):
        await db.commit()
    await db.rollback()


@pytest.mark.parametrize("minutes", [0, -5, 24 * 60 + 1])
async def test_minutes_between_one_minute_and_a_day(client, world: World, setup: Setup, minutes):
    response = await client.post(
        setup.time_url(setup.task), headers=auth(world.member_a, world.org_a), json=entry(minutes)
    )
    assert response.status_code == 422


async def test_no_time_in_the_future(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    future = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
    response = await client.post(setup.time_url(setup.task), headers=headers, json=entry(30, future))
    assert (response.status_code, response.json()["detail"]) == (
        422,
        "Time cannot be logged in the future",
    )
    today = datetime.date.today().isoformat()
    assert (await client.post(setup.time_url(setup.task), headers=headers, json=entry(30, today))).status_code == 201


async def test_permissions(client, world: World, setup: Setup, factory: Factory):
    mine = await factory.time_entry(setup.task, world.member_a, 60)
    admins = await factory.time_entry(setup.task, world.admin_a, 60)

    # Viewer reads, cannot log
    headers = auth(setup.viewer, world.org_a)
    assert (await client.get(setup.time_url(setup.task), headers=headers)).status_code == 200
    assert (await client.post(setup.time_url(setup.task), headers=headers, json=entry(30))).status_code == 403

    # Member edits its own entries only
    headers = auth(world.member_a, world.org_a)
    response = await client.patch(f"{setup.url}/time/{mine.time_entry_id}", headers=headers, json={"minutes": 45})
    assert (response.status_code, response.json()["minutes"]) == (200, 45)
    response = await client.patch(f"{setup.url}/time/{admins.time_entry_id}", headers=headers, json={"minutes": 45})
    assert response.status_code == 403
    assert (await client.delete(f"{setup.url}/time/{admins.time_entry_id}", headers=headers)).status_code == 403

    # Project admin changes anyone's
    headers = auth(world.admin_a, world.org_a)
    assert (await client.delete(f"{setup.url}/time/{mine.time_entry_id}", headers=headers)).status_code == 204
    assert (await client.delete(f"{setup.url}/time/{mine.time_entry_id}", headers=headers)).status_code == 404

    # Another organization does not see the project
    response = await client.get(setup.time_url(setup.task), headers=auth(world.admin_b, world.org_b))
    assert response.status_code == 404


async def test_update_entry(client, world: World, setup: Setup, factory: Factory):
    item = await factory.time_entry(setup.task, world.member_a, 60, comment="Draft")
    url = f"{setup.url}/time/{item.time_entry_id}"
    headers = auth(world.member_a, world.org_a)
    response = await client.patch(url, headers=headers, json={"work_date": "2026-09-30", "comment": None})
    assert (response.json()["work_date"], response.json()["comment"]) == ("2026-09-30", None)
    for body in ({"minutes": None}, {"work_date": None}, {"work_date": "2999-01-01"}):
        assert (await client.patch(url, headers=headers, json=body)).status_code == 422


# Totals


async def test_totals_roll_up(client, world: World, setup: Setup, factory: Factory):
    await factory.time_entry(setup.task, world.member_a, 120)
    await factory.time_entry(setup.subtask, world.member_a, 30)
    await factory.time_entry(setup.bug, world.admin_a, 15)
    headers = auth(world.member_a, world.org_a)

    async def read(task: Task) -> dict:
        return (await client.get(f"{setup.url}/tasks/{task.number}", headers=headers)).json()

    epic, task, subtask, bug = [await read(t) for t in (setup.epic, setup.task, setup.subtask, setup.bug)]
    assert (epic["logged_minutes"], epic["estimate_minutes"], epic["total_estimate_minutes"]) == (150, None, 480)
    assert (task["logged_minutes"], task["estimate_minutes"], task["total_estimate_minutes"]) == (150, 480, 480)
    assert (subtask["logged_minutes"], subtask["total_estimate_minutes"]) == (30, None)
    assert (bug["logged_minutes"], bug["total_estimate_minutes"]) == (15, 60)

    # Entries of a task include its subtasks; of an epic, everything below it
    body = (await client.get(setup.time_url(setup.task), headers=headers)).json()
    assert (body["total_minutes"], sorted(e["task"]["identifier"] for e in body["entries"])) == (
        150,
        ["ATH-2", "ATH-3"],
    )
    assert (await client.get(setup.time_url(setup.epic), headers=headers)).json()["total_minutes"] == 150

    # Sort the backlog by logged time and by estimate
    body = (await client.get(f"{setup.url}/tasks", headers=headers, params={"sort": "logged", "order": "desc"})).json()
    assert [t["number"] for t in body["items"]] == [1, 2, 3, 4]
    body = (await client.get(f"{setup.url}/tasks", headers=headers, params={"sort": "estimate"})).json()
    assert [t["number"] for t in body["items"]] == [4, 1, 2, 3]  # 60, 480, 480 (by number), none


# Estimates


async def test_estimates(client, world: World, setup: Setup):
    headers = auth(world.member_a, world.org_a)
    response = await client.post(
        f"{setup.url}/tasks", headers=headers, json={"title": "New", "estimate_minutes": 90}
    )
    assert response.json()["estimate_minutes"] == 90
    number = response.json()["number"]

    response = await client.patch(f"{setup.url}/tasks/{number}", headers=headers, json={"estimate_minutes": None})
    assert response.json()["estimate_minutes"] is None
    for item in (setup.epic, setup.subtask):
        response = await client.patch(
            f"{setup.url}/tasks/{item.number}", headers=headers, json={"estimate_minutes": 60}
        )
        assert (response.status_code, response.json()["detail"]) == (422, "Only tasks and bugs have an estimate")
    response = await client.post(
        f"{setup.url}/tasks", headers=headers, json={"type": "epic", "title": "E", "estimate_minutes": 60}
    )
    assert response.status_code == 422
    response = await client.patch(f"{setup.url}/tasks/{number}", headers=headers, json={"estimate_minutes": 0})
    assert response.status_code == 422


# Deletion


async def test_entries_go_with_their_task(client, world: World, setup: Setup, factory: Factory, db):
    await factory.time_entry(setup.subtask, world.member_a, 30)
    await factory.time_entry(setup.bug, world.member_a, 30)
    headers = auth(world.admin_a, world.org_a)

    # Deleting the epic keeps its task (and the entries)
    assert (await client.delete(f"{setup.url}/tasks/{setup.epic.number}", headers=headers)).status_code == 204
    assert (await db.execute(select(func.count()).select_from(TimeEntry))).scalar_one() == 2
    # Deleting the task deletes its subtask's entries
    assert (await client.delete(f"{setup.url}/tasks/{setup.task.number}", headers=headers)).status_code == 204
    assert (await db.execute(select(func.count()).select_from(TimeEntry))).scalar_one() == 1


async def test_entries_survive_leaving_the_project(client, world: World, setup: Setup, factory: Factory):
    await factory.time_entry(setup.task, world.member_a, 30)
    headers = auth(world.admin_a, world.org_a)
    response = await client.delete(f"{setup.url}/members/{world.member_a.user_id}", headers=headers)
    assert response.status_code == 204
    body = (await client.get(setup.time_url(setup.task), headers=headers)).json()
    assert body["entries"][0]["user"]["email"] == "member@a.example.com"


# Report


async def test_report(client, world: World, setup: Setup, factory: Factory):
    day = datetime.date
    await factory.time_entry(setup.task, world.member_a, 120, day(2026, 9, 28))  # Monday
    await factory.time_entry(setup.subtask, world.member_a, 30, day(2026, 10, 4))  # Sunday, same week
    await factory.time_entry(setup.bug, world.admin_a, 45, day(2026, 10, 12))
    await factory.time_entry(setup.bug, world.admin_a, 15, day(2026, 8, 1))  # before the period
    headers = auth(setup.viewer, world.org_a)

    body = (
        await client.get(f"{setup.url}/time/report", headers=headers, params={"from": "2026-09-28", "to": "2026-10-18"})
    ).json()
    assert (body["total_minutes"], body["entry_count"], body["estimate_minutes"]) == (195, 3, 540)
    assert body["logged_on_estimated_minutes"] == 195
    assert [(e["epic"] and e["epic"]["identifier"], e["estimate_minutes"], e["logged_minutes"]) for e in body["by_epic"]] == [
        ("ATH-1", 480, 150),
        (None, 60, 45),
    ]
    assert [(u["user"]["email"], u["minutes"]) for u in body["by_user"]] == [
        ("member@a.example.com", 150),
        ("admin@a.example.com", 45),
    ]
    assert [(w["week_start"], w["minutes"]) for w in body["by_week"]] == [
        ("2026-09-28", 150),
        ("2026-10-05", 0),
        ("2026-10-12", 45),
    ]
    assert [(u["user"]["email"], u["week_start"], u["minutes"]) for u in body["by_user_week"]] == [
        ("member@a.example.com", "2026-09-28", 150),
        ("admin@a.example.com", "2026-10-12", 45),
    ]

    # Without a period: everything, weeks from the first to the last entry
    body = (await client.get(f"{setup.url}/time/report", headers=headers)).json()
    assert (body["total_minutes"], body["by_week"][0]["week_start"], body["by_week"][-1]["week_start"]) == (
        210,
        "2026-07-27",
        "2026-10-12",
    )

    params = {"from": "2026-10-10", "to": "2026-10-01"}
    assert (await client.get(f"{setup.url}/time/report", headers=headers, params=params)).status_code == 422


async def test_empty_report(client, world: World, setup: Setup):
    body = (await client.get(f"{setup.url}/time/report", headers=auth(world.member_a, world.org_a))).json()
    assert (body["total_minutes"], body["by_user"], body["by_week"], body["by_user_week"]) == (0, [], [], [])
    assert [e["epic"]["identifier"] for e in body["by_epic"] if e["epic"]] == ["ATH-1"]
