"""The ``contributor`` organization role (shown as "Miembro"): the lowest one.

It works on the projects it belongs to (creating tasks) and sees its own workspace, and
nothing else: no projects created, no people or workflow of a project managed (its project
role is capped at ``member`` even if it was given ``admin``), nothing of the organization
(members, teams).
"""

from dataclasses import dataclass

import pytest

from conftest import Factory, World, auth

from app.modules.memberships.models import MembershipRole
from app.modules.projects.models import Project, ProjectRole
from app.modules.users.models import User


@dataclass
class Setup:
    contributor: User
    project: Project

    @property
    def url(self) -> str:
        return f"/projects/{self.project.project_id}"


@pytest.fixture
async def setup(world: World, factory: Factory) -> Setup:
    """ATH of org_a, where the contributor was made a project admin (which must not count)."""
    contributor = await factory.user("contributor@a.example.com")
    await factory.membership(contributor, world.org_a, MembershipRole.CONTRIBUTOR)
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    await factory.project_member(project, contributor, ProjectRole.ADMIN)
    return Setup(contributor, project)


def as_contributor(setup: Setup, world: World) -> dict:
    return auth(setup.contributor, world.org_a)


# What it does


async def test_it_sees_its_workspace_and_creates_tasks(client, world: World, setup: Setup):
    headers = as_contributor(setup, world)
    assert (await client.get("/organizations/current", headers=headers)).json()["role"] == "contributor"
    assert (await client.get("/home/summary", headers=headers)).status_code == 200
    listing = (await client.get("/projects", headers=headers)).json()
    assert [p["key"] for p in listing["items"]] == ["ATH"]

    response = await client.post(f"{setup.url}/tasks", headers=headers, json={"title": "Mine"})
    assert response.status_code == 201, response.text
    number = response.json()["number"]
    # it edits the tasks of the project like any project member
    edit = await client.patch(f"{setup.url}/tasks/{number}", headers=headers, json={"priority": "high"})
    assert edit.status_code == 200
    assert (await client.get(f"{setup.url}/members", headers=headers)).status_code == 200
    assert (await client.get(f"{setup.url}/workflow", headers=headers)).status_code == 200


async def test_it_only_sees_the_projects_it_belongs_to(client, world: World, setup: Setup, factory: Factory):
    other = await factory.project(world.org_a, "OTH", "Other", world.admin_a)
    headers = as_contributor(setup, world)
    assert (await client.get(f"/projects/{other.project_id}", headers=headers)).status_code == 404
    assert (await client.get(f"/projects/{other.project_id}/tasks", headers=headers)).status_code == 404


# What it cannot do


async def test_it_cannot_create_projects(client, world: World, setup: Setup):
    headers = as_contributor(setup, world)
    assert (await client.post("/projects", headers=headers, json={"key": "NEW", "name": "New"})).status_code == 403
    plan = {"project": {"key": "NEW", "name": "New"}, "epics": []}
    assert (await client.post("/projects/from-plan", headers=headers, json=plan)).status_code == 403


async def test_its_project_role_is_capped_at_member(client, world: World, setup: Setup):
    headers = as_contributor(setup, world)
    assert (await client.get(setup.url, headers=headers)).json()["role"] == "member"
    listed = (await client.get("/projects", headers=headers)).json()["items"][0]
    assert listed["role"] == "member"
    home = (await client.get("/home/projects", headers=headers)).json()["items"][0]
    assert home["role"] == "member"
    # while the stored role is untouched: an admin sees what it was given
    given = (await client.get(f"{setup.url}/members", headers=auth(world.admin_a, world.org_a))).json()
    assert [(m["email"], m["role"]) for m in given] == [("contributor@a.example.com", "admin")]


async def test_it_cannot_manage_the_project_nor_its_people_nor_its_workflow(
    client, world: World, setup: Setup, factory: Factory
):
    headers = as_contributor(setup, world)
    other = await factory.user("someone@a.example.com")
    await factory.membership(other, world.org_a, MembershipRole.MEMBER)

    assert (await client.patch(setup.url, headers=headers, json={"name": "Renamed"})).status_code == 403
    assert (await client.delete(setup.url, headers=headers)).status_code == 403
    # people
    add = await client.post(f"{setup.url}/members", headers=headers, json={"user_id": str(other.user_id), "role": "member"})
    assert add.status_code == 403
    me = f"{setup.url}/members/{setup.contributor.user_id}"
    assert (await client.patch(me, headers=headers, json={"role": "viewer"})).status_code == 403
    assert (await client.delete(me, headers=headers)).status_code == 403
    # workflow
    assert (await client.post(f"{setup.url}/workflow/statuses", headers=headers, json={"name": "QA", "category": "in_progress"})).status_code == 403
    assert (await client.put(f"{setup.url}/workflow/transitions", headers=headers, json={"transitions": []})).status_code == 403


async def test_it_cannot_delete_tasks(client, world: World, setup: Setup, factory: Factory):
    task = await factory.task(setup.project, "Task", world.admin_a)
    assert (await client.delete(f"{setup.url}/tasks/{task.number}", headers=as_contributor(setup, world))).status_code == 403


@pytest.mark.parametrize(
    "path",
    ["/members", "/members/stats", "/teams", "/teams/stats"],
)
async def test_it_does_not_read_the_organization(client, world: World, setup: Setup, path):
    assert (await client.get(path, headers=as_contributor(setup, world))).status_code == 403
    # the Project Manager and the admin still do
    assert (await client.get(path, headers=auth(world.member_a, world.org_a))).status_code == 200
    assert (await client.get(path, headers=auth(world.admin_a, world.org_a))).status_code == 200


async def test_it_does_not_read_a_member_nor_a_team(client, world: World, setup: Setup):
    headers = as_contributor(setup, world)
    assert (await client.get(f"/members/{world.admin_a.user_id}", headers=headers)).status_code == 403
    assert (await client.get(f"/teams/{world.team_a.team_id}", headers=headers)).status_code == 403
    assert (await client.get(f"/teams/{world.team_a.team_id}/members", headers=headers)).status_code == 403


# Who assigns the role


async def test_an_admin_adds_and_changes_the_role(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    created = await client.post(
        "/members",
        headers=headers,
        json={"email": "new@a.example.com", "password": "a-long-password", "role": "contributor"},
    )
    assert created.status_code == 201
    assert created.json()["role"] == "contributor"

    changed = await client.patch(f"/members/{world.member_a.user_id}", headers=headers, json={"role": "contributor"})
    assert changed.status_code == 200 and changed.json()["role"] == "contributor"
    listing = (await client.get("/members", headers=headers)).json()["items"]
    assert {m["email"]: m["role"] for m in listing}["member@a.example.com"] == "contributor"
    # and back to Project Manager
    back = await client.patch(f"/members/{world.member_a.user_id}", headers=headers, json={"role": "member"})
    assert back.json()["role"] == "member"


async def test_a_project_manager_cannot_assign_roles(client, world: World, setup: Setup):
    response = await client.patch(
        f"/members/{setup.contributor.user_id}", headers=auth(world.member_a, world.org_a), json={"role": "member"}
    )
    assert response.status_code == 403


async def test_the_last_admin_rule_is_not_affected(client, world: World):
    response = await client.patch(
        f"/members/{world.admin_a.user_id}", headers=auth(world.admin_a, world.org_a), json={"role": "contributor"}
    )
    assert response.status_code == 409
