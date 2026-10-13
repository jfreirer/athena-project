"""Teams: any member reads, admin (or superadmin) writes."""

import pytest

from conftest import World, auth


async def test_member_reads_teams(client, world: World):
    headers = auth(world.member_a, world.org_a)
    assert (await client.get("/teams", headers=headers)).status_code == 200
    assert (await client.get(f"/teams/{world.team_a.team_id}", headers=headers)).status_code == 200
    response = await client.get(f"/teams/{world.team_a.team_id}/members", headers=headers)
    assert response.status_code == 200


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("POST", "/teams", {"name": "New"}),
        ("PATCH", "/teams/{team}", {"name": "Renamed"}),
        ("DELETE", "/teams/{team}", None),
        ("POST", "/teams/{team}/members", {"user_id": "{admin}"}),
        ("DELETE", "/teams/{team}/members/{member}", None),
    ],
)
async def test_team_writes_require_admin(client, world: World, method, path, body):
    values = {
        "team": world.team_a.team_id,
        "admin": world.admin_a.user_id,
        "member": world.member_a.user_id,
    }
    url = path.format(**values)
    json = {k: v.format(**values) for k, v in body.items()} if body else None

    response = await client.request(method, url, headers=auth(world.member_a, world.org_a), json=json)
    assert response.status_code == 403

    # Admin of another organization: not even a member here
    response = await client.request(method, url, headers=auth(world.admin_b, world.org_a), json=json)
    assert response.status_code == 403

    response = await client.request(method, url, headers=auth(world.admin_a, world.org_a), json=json)
    assert response.status_code < 300


async def test_superadmin_manages_teams_without_membership(client, world: World):
    headers = auth(world.superadmin, world.org_b)
    response = await client.post("/teams", headers=headers, json={"name": "Ops"})
    assert response.status_code == 201
    team = response.json()
    assert team["organization_id"] == str(world.org_b.organization_id)
    assert team["created_by"] == str(world.superadmin.user_id)

    response = await client.post(
        f"/teams/{team['team_id']}/members", headers=headers, json={"user_id": str(world.admin_b.user_id)}
    )
    assert response.status_code == 201

    response = await client.delete(f"/teams/{team['team_id']}", headers=headers)
    assert response.status_code == 204


async def test_teams_stay_isolated_between_organizations(client, world: World):
    response = await client.get(f"/teams/{world.team_a.team_id}", headers=auth(world.admin_b, world.org_b))
    assert response.status_code == 404


# Listing and stats


async def test_list_is_paginated_with_member_counts(client, world: World, factory):
    await factory.team(world.org_a, "frontend", world.admin_a)  # sorted case-insensitively
    await factory.team(world.org_a, "Data", world.admin_a)
    headers = auth(world.member_a, world.org_a)

    body = (await client.get("/teams", headers=headers, params={"page_size": 2})).json()
    assert (body["total"], body["pages"]) == (3, 2)
    assert [(t["name"], t["member_count"]) for t in body["items"]] == [("Backend", 1), ("Data", 0)]

    body = (await client.get("/teams", headers=headers, params={"page": 2, "page_size": 2})).json()
    assert [t["name"] for t in body["items"]] == ["frontend"]


async def test_stats(client, world: World, factory):
    data = await factory.team(world.org_a, "Data", world.admin_a)
    await factory.team(world.org_a, "Empty", world.admin_a)
    await factory.team_member(data, world.member_a)  # member_a in two teams: counted once
    await factory.team_member(data, world.admin_a)

    response = await client.get("/teams/stats", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 200
    assert response.json() == {
        "teams": 3,
        "empty_teams": 1,
        "largest_team": 2,
        "average_team_size": 1.0,  # 3 team memberships / 3 teams
        "members_total": 2,
        "members_with_team": 2,
        "members_without_team": 0,
    }


async def test_stats_without_teams(client, world: World):
    response = await client.get("/teams/stats", headers=auth(world.admin_b, world.org_b))
    assert response.json() == {
        "teams": 0,
        "empty_teams": 0,
        "largest_team": 0,
        "average_team_size": 0,
        "members_total": 1,
        "members_with_team": 0,
        "members_without_team": 1,
    }


async def test_stats_of_foreign_organization_are_hidden(client, world: World):
    response = await client.get("/teams/stats", headers=auth(world.member_a, world.org_b))
    assert response.status_code == 403
