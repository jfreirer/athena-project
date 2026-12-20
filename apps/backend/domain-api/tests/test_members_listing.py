"""Pagination of GET /members and the KPIs of GET /members/stats."""

import datetime

from sqlalchemy import update

from app.modules.memberships.models import Membership, MembershipRole
from conftest import World, auth


async def _add_members(factory, world: World, count: int):
    """Adds ``count`` members to org_a named user00, user01... (sorted after admin/member)."""
    users = []
    for index in range(count):
        user = await factory.user(f"user{index:02d}@a.example.com")
        await factory.membership(user, world.org_a, MembershipRole.MEMBER)
        users.append(user)
    return users


# Pagination


async def test_list_is_paginated(client, world: World, factory):
    await _add_members(factory, world, 23)  # 25 members in org_a
    headers = auth(world.member_a, world.org_a)

    response = await client.get("/members", headers=headers, params={"page_size": 10})
    assert response.status_code == 200
    body = response.json()
    assert (body["total"], body["page"], body["page_size"], body["pages"]) == (25, 1, 10, 3)
    assert len(body["items"]) == 10

    last = (await client.get("/members", headers=headers, params={"page": 3, "page_size": 10})).json()
    assert len(last["items"]) == 5


async def test_pages_do_not_overlap_and_cover_everything(client, world: World, factory):
    await _add_members(factory, world, 13)  # 15 members
    headers = auth(world.admin_a, world.org_a)

    seen = []
    for page in (1, 2, 3, 4):
        body = (
            await client.get("/members", headers=headers, params={"page": page, "page_size": 4})
        ).json()
        seen += [member["user_id"] for member in body["items"]]

    assert len(seen) == 15
    assert len(set(seen)) == 15


async def test_default_page_size(client, world: World):
    body = (await client.get("/members", headers=auth(world.member_a, world.org_a))).json()
    assert (body["page"], body["page_size"], body["pages"], body["total"]) == (1, 20, 1, 2)


async def test_page_beyond_the_last_is_empty(client, world: World):
    response = await client.get(
        "/members", headers=auth(world.member_a, world.org_a), params={"page": 9}
    )
    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["total"] == 2


async def test_invalid_pagination_params(client, world: World):
    headers = auth(world.member_a, world.org_a)
    for params in ({"page": 0}, {"page_size": 0}, {"page_size": 101}, {"page": "x"}):
        response = await client.get("/members", headers=headers, params=params)
        assert response.status_code == 422, params


# Stats


async def test_stats_count_every_member_of_the_organization(client, world: World, factory, db):
    extra = await _add_members(factory, world, 3)
    disabled = await factory.user("gone@a.example.com", disabled=True)
    await factory.membership(disabled, world.org_a, MembershipRole.ADMIN)
    # Two members joined before the last 30 days
    now = datetime.datetime.now(datetime.UTC)
    for user, days_ago in ((extra[0], 90), (extra[1], 45)):
        await db.execute(
            update(Membership)
            .where(Membership.user_id == user.user_id)
            .values(created_at=now - datetime.timedelta(days=days_ago))
        )
    await db.commit()

    response = await client.get("/members/stats", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 200
    # org_a: admin_a (admin), member_a (member), 3 extra members, 1 disabled admin
    assert response.json() == {
        "total": 6,
        "admins": 2,
        "members": 4,
        "active": 5,
        "disabled": 1,
        "recent": 4,
        "recent_days": 30,
    }


async def test_stats_are_isolated_per_organization(client, world: World):
    body = (await client.get("/members/stats", headers=auth(world.admin_b, world.org_b))).json()
    assert (body["total"], body["admins"], body["members"]) == (1, 1, 0)


async def test_stats_of_foreign_organization_are_hidden(client, world: World):
    response = await client.get("/members/stats", headers=auth(world.member_a, world.org_b))
    assert response.status_code == 403


async def test_superadmin_reads_stats_of_any_organization(client, world: World):
    response = await client.get("/members/stats", headers=auth(world.superadmin, world.org_b))
    assert response.status_code == 200
    assert response.json()["total"] == 1


# Search


async def test_search_by_email_or_name(client, world: World, factory):
    await factory.user("ana.lopez@a.example.com")  # not a member of org_a: never returned
    lucia = await factory.user("lucia@a.example.com")
    await factory.membership(lucia, world.org_a, MembershipRole.MEMBER)
    headers = auth(world.member_a, world.org_a)

    body = (await client.get("/members", headers=headers, params={"search": "LUC"})).json()
    assert [m["email"] for m in body["items"]] == ["lucia@a.example.com"]
    assert body["total"] == 1

    # factory full names are the title-cased local part: "Admin", "Member", "Lucia"
    body = (await client.get("/members", headers=headers, params={"search": " admin "})).json()
    assert [m["email"] for m in body["items"]] == ["admin@a.example.com"]


async def test_search_treats_wildcards_literally(client, world: World):
    headers = auth(world.member_a, world.org_a)
    for term in ("%", "_", "\\"):
        body = (await client.get("/members", headers=headers, params={"search": term})).json()
        assert body["total"] == 0, term


async def test_empty_search_returns_everyone(client, world: World):
    body = (
        await client.get("/members", headers=auth(world.member_a, world.org_a), params={"search": ""})
    ).json()
    assert body["total"] == 2


# Detail


async def test_member_detail_with_teams(client, world: World, factory):
    data = await factory.team(world.org_a, "data", world.admin_a)
    await factory.team_member(data, world.member_a)
    other_org_team = await factory.team(world.org_b, "Ops", world.admin_b)  # never shown
    assert other_org_team

    response = await client.get(
        f"/members/{world.member_a.user_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["email"], body["role"], body["disabled"]) == ("member@a.example.com", "member", False)
    # Ordered case-insensitively: "Backend" (team_a, from the world fixture) then "data"
    assert [team["name"] for team in body["teams"]] == ["Backend", "data"]
    assert {"team_id", "name", "description", "added_at"} <= body["teams"][0].keys()


async def test_any_member_reads_member_detail(client, world: World):
    response = await client.get(
        f"/members/{world.admin_a.user_id}", headers=auth(world.member_a, world.org_a)
    )
    assert response.status_code == 200
    assert response.json()["teams"] == []


async def test_detail_of_a_user_outside_the_organization_is_404(client, world: World):
    import uuid

    for user_id in (world.admin_b.user_id, uuid.uuid4()):
        response = await client.get(f"/members/{user_id}", headers=auth(world.admin_a, world.org_a))
        assert response.status_code == 404


async def test_detail_in_foreign_organization_is_403(client, world: World):
    response = await client.get(
        f"/members/{world.admin_b.user_id}", headers=auth(world.member_a, world.org_b)
    )
    assert response.status_code == 403


async def test_superadmin_reads_member_detail_anywhere(client, world: World):
    response = await client.get(
        f"/members/{world.admin_b.user_id}", headers=auth(world.superadmin, world.org_b)
    )
    assert response.status_code == 200


async def test_each_member_comes_with_its_teams(client, world: World, factory):
    data = await factory.team(world.org_a, "Data", world.admin_a)
    frontend = await factory.team(world.org_a, "frontend", world.admin_a)
    await factory.team_member(data, world.member_a)
    await factory.team_member(frontend, world.member_a)
    await factory.team_member(data, world.admin_a)

    body = (await client.get("/members", headers=auth(world.member_a, world.org_a))).json()
    teams = {m["email"]: [team["name"] for team in m["teams"]] for m in body["items"]}
    # Teams by name, case-insensitively (member_a also belongs to the fixture's "Backend")
    assert teams["member@a.example.com"] == ["Backend", "Data", "frontend"]
    assert teams["admin@a.example.com"] == ["Data"]
