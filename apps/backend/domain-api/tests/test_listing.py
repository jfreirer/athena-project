"""Search and sorting of the listings: members, teams and organizations (superadmin)."""

import datetime

import pytest
from sqlalchemy import update

from app.modules.memberships.models import Membership, MembershipRole
from app.modules.organizations.models import Organization
from app.modules.projects.models import Project, ProjectRole
from app.modules.teams.models import Team
from conftest import Factory, World, auth


async def listed(client, url: str, headers: dict, key: str, **params) -> list:
    response = await client.get(url, headers=headers, params=params)
    assert response.status_code == 200, response.text
    return [item[key] for item in response.json()["items"]]


# Members


@pytest.fixture
async def members(world: World, factory: Factory, db):
    """org_a: admin_a (Admin), member_a (Member), plus Zoe and an unnamed user, joined in
    a known order (oldest first: zoe, admin, nameless, member)."""
    zoe = await factory.user("zoe@a.example.com")
    nameless = await factory.user("nameless@a.example.com")
    nameless.full_name = None
    await db.commit()
    await factory.membership(zoe, world.org_a, MembershipRole.ADMIN)
    await factory.membership(nameless, world.org_a, MembershipRole.MEMBER)
    order = [zoe, world.admin_a, nameless, world.member_a]
    for days, user in zip((40, 30, 20, 10), order, strict=True):
        await db.execute(
            update(Membership)
            .where(Membership.user_id == user.user_id)
            .values(created_at=Membership.created_at - datetime.timedelta(days=days))
        )
    await db.commit()


@pytest.mark.parametrize(
    "params, expected",
    [
        ({}, ["admin", "member", "nameless", "zoe"]),  # name (or email), asc
        ({"order": "desc"}, ["zoe", "nameless", "member", "admin"]),
        ({"sort": "email"}, ["admin", "member", "nameless", "zoe"]),
        ({"sort": "role"}, ["admin", "zoe", "member", "nameless"]),  # ties by name
        ({"sort": "role", "order": "desc"}, ["member", "nameless", "admin", "zoe"]),
        ({"sort": "joined_at"}, ["zoe", "admin", "nameless", "member"]),
        ({"sort": "joined_at", "order": "desc"}, ["member", "nameless", "admin", "zoe"]),
    ],
)
async def test_members_sorting(client, world: World, members, params, expected):
    emails = await listed(client, "/members", auth(world.member_a, world.org_a), "email", **params)
    assert [email.split("@")[0] for email in emails] == expected


async def test_members_sorting_keeps_pages_consistent(client, world: World, members):
    headers = auth(world.member_a, world.org_a)
    params = {"sort": "role", "page_size": 3}
    first = await listed(client, "/members", headers, "email", page=1, **params)
    second = await listed(client, "/members", headers, "email", page=2, **params)
    assert len(set(first + second)) == 4


async def test_members_search_and_sort_together(client, world: World, members):
    headers = auth(world.member_a, world.org_a)
    emails = await listed(client, "/members", headers, "email", search="a.example", order="desc")
    assert emails[0] == "zoe@a.example.com"


@pytest.mark.parametrize("params", [{"sort": "password"}, {"order": "up"}, {"search": "x" * 256}])
async def test_invalid_listing_params(client, world: World, params):
    response = await client.get("/members", headers=auth(world.member_a, world.org_a), params=params)
    assert response.status_code == 422


# Teams


@pytest.fixture
async def teams(world: World, factory: Factory, db):
    """org_a: Backend (team_a, 1 member, created first), data (2 members), Frontend (0)."""
    data = await factory.team(world.org_a, "data", world.admin_a)
    frontend = await factory.team(world.org_a, "Frontend", world.admin_a)
    data.description = "Pipelines and analytics"
    await factory.team_member(data, world.admin_a)
    await factory.team_member(data, world.member_a)
    await db.execute(
        update(Team)
        .where(Team.team_id == frontend.team_id)
        .values(created_at=Team.created_at + datetime.timedelta(days=1))
    )
    await db.commit()


@pytest.mark.parametrize(
    "params, expected",
    [
        ({}, ["Backend", "data", "Frontend"]),  # case-insensitive
        ({"order": "desc"}, ["Frontend", "data", "Backend"]),
        ({"sort": "member_count"}, ["Frontend", "Backend", "data"]),
        ({"sort": "member_count", "order": "desc"}, ["data", "Backend", "Frontend"]),
        ({"sort": "created_at", "order": "desc"}, ["Frontend", "data", "Backend"]),
        ({"search": "ANALYTICS"}, ["data"]),  # description
        ({"search": "end"}, ["Backend", "Frontend"]),
        ({"search": "%"}, []),
    ],
)
async def test_teams_search_and_sorting(client, world: World, teams, params, expected):
    names = await listed(client, "/teams", auth(world.member_a, world.org_a), "name", **params)
    assert names == expected


async def test_teams_total_counts_matching_teams(client, world: World, teams):
    response = await client.get(
        "/teams", headers=auth(world.member_a, world.org_a), params={"search": "end"}
    )
    assert response.json()["total"] == 2


# Organizations (superadmin)


@pytest.fixture
async def organizations(world: World, factory: Factory, db):
    """Org A (a.test, 2 members), Org B (b.test, 1), Zeta (no description, 0, newest)."""
    zeta = await factory.organization("Zeta")
    await db.execute(
        update(Organization)
        .where(Organization.organization_id == zeta.organization_id)
        .values(created_at=Organization.created_at + datetime.timedelta(days=1))
    )
    await db.commit()


@pytest.mark.parametrize(
    "params, expected",
    [
        ({}, ["Org A", "Org B", "Zeta"]),
        ({"order": "desc"}, ["Zeta", "Org B", "Org A"]),
        ({"sort": "description"}, ["Org A", "Org B", "Zeta"]),  # no description: always last
        ({"sort": "description", "order": "desc"}, ["Org B", "Org A", "Zeta"]),
        ({"sort": "member_count", "order": "desc"}, ["Org A", "Org B", "Zeta"]),
        ({"sort": "created_at", "order": "desc"}, ["Zeta", "Org B", "Org A"]),
        ({"search": "b.TEST"}, ["Org B"]),
        ({"search": "org"}, ["Org A", "Org B"]),
    ],
)
async def test_organizations_search_and_sorting(client, world: World, organizations, params, expected):
    names = await listed(client, "/organizations/all", auth(world.superadmin), "name", **params)
    assert names == expected


# Projects


@pytest.fixture
async def projects(world: World, factory: Factory, db):
    """org_a: ATH "Athena" (2 members, oldest), web "website" (0), DATA "Data" (1,
    newest, described as "Pipelines"). member_a only belongs to ATH and DATA."""
    ath = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    await factory.project(world.org_a, "WEB", "website", world.admin_a)
    data = await factory.project(world.org_a, "DATA", "Data", world.admin_a)
    data.description = "Pipelines"
    await factory.project_member(ath, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(ath, world.member_a)
    await factory.project_member(data, world.member_a)
    for project, days in ((ath, -1), (data, 1)):
        await db.execute(
            update(Project)
            .where(Project.project_id == project.project_id)
            .values(created_at=Project.created_at + datetime.timedelta(days=days))
        )
    await db.commit()


@pytest.mark.parametrize(
    "params, expected",
    [
        ({}, ["ATH", "DATA", "WEB"]),  # by name, case-insensitive: Athena, Data, website
        ({"order": "desc"}, ["WEB", "DATA", "ATH"]),
        ({"sort": "key", "order": "desc"}, ["WEB", "DATA", "ATH"]),
        ({"sort": "member_count", "order": "desc"}, ["ATH", "DATA", "WEB"]),
        ({"sort": "created_at", "order": "desc"}, ["DATA", "WEB", "ATH"]),
        ({"search": "pipe"}, ["DATA"]),  # description
        ({"search": "web"}, ["WEB"]),  # key or name
        ({"search": "at"}, ["ATH", "DATA"]),
    ],
)
async def test_projects_search_and_sorting(client, world: World, projects, params, expected):
    keys = await listed(client, "/projects", auth(world.admin_a, world.org_a), "key", **params)
    assert keys == expected


async def test_projects_search_only_within_visible_projects(client, world: World, projects, db):
    # as a "Miembro", member_a only finds the projects it belongs to (ATH and DATA, not WEB)
    await db.execute(
        update(Membership)
        .where(Membership.user_id == world.member_a.user_id)
        .values(role=MembershipRole.CONTRIBUTOR)
    )
    await db.commit()
    headers = auth(world.member_a, world.org_a)
    assert await listed(client, "/projects", headers, "key", search="e") == ["ATH", "DATA"]
    response = await client.get("/projects", headers=headers, params={"search": "website"})
    assert response.json()["total"] == 0


async def test_a_project_manager_searches_every_project(client, world: World, projects):
    headers = auth(world.member_a, world.org_a)
    response = await client.get("/projects", headers=headers, params={"search": "website"})
    assert [p["key"] for p in response.json()["items"]] == ["WEB"]
