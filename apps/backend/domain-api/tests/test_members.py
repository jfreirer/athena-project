"""Members of the active organization: list (any member), add/change role/remove (admin)."""

import asyncio

from conftest import PASSWORD, World, auth


def emails(response) -> list[str]:
    body = response.json()
    # /members is paginated; /teams/{id}/members is a plain list
    rows = body["items"] if isinstance(body, dict) else body
    return [member["email"] for member in rows]


# List


async def test_member_lists_organization_members(client, world: World):
    response = await client.get("/members", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 200
    assert {(m["email"], m["role"]) for m in response.json()["items"]} == {
        ("admin@a.example.com", "admin"),
        ("member@a.example.com", "member"),
    }


async def test_members_of_foreign_organization_are_hidden(client, world: World):
    response = await client.get("/members", headers=auth(world.member_a, world.org_b))
    assert response.status_code == 403


# Add


async def test_member_cannot_add_members(client, world: World):
    response = await client.post(
        "/members", headers=auth(world.member_a, world.org_a), json={"email": "admin@b.example.com"}
    )
    assert response.status_code == 403


async def test_admin_adds_existing_user(client, world: World):
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        # password/full_name are ignored for existing users
        json={"email": " Admin@B.example.com ", "role": "admin", "password": "ignored-password"},
    )
    assert response.status_code == 201
    assert (response.json()["email"], response.json()["role"]) == ("admin@b.example.com", "admin")

    response = await client.post(
        "/members", headers=auth(world.admin_a, world.org_a), json={"email": "admin@b.example.com"}
    )
    assert response.status_code == 409


async def test_unknown_email_without_password_is_rejected(client, world: World):
    response = await client.post(
        "/members", headers=auth(world.admin_a, world.org_a), json={"email": "ghost@a.example.com"}
    )
    assert response.status_code == 422


async def test_admin_creates_user_and_membership(client, world: World):
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "new@a.example.com", "full_name": "New Person", "password": PASSWORD},
    )
    assert response.status_code == 201
    assert response.json()["role"] == "member"  # default

    login = await client.post("/auth/token", data={"username": "new@a.example.com", "password": PASSWORD})
    assert login.status_code == 200


async def test_add_rejects_removed_roles(client, world: World):
    for role in ("owner", "guest", "superadmin"):
        response = await client.post(
            "/members",
            headers=auth(world.admin_a, world.org_a),
            json={"email": "admin@b.example.com", "role": role},
        )
        assert response.status_code == 422, role


# Change role


async def test_member_cannot_change_roles(client, world: World):
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.member_a, world.org_a),
        json={"role": "admin"},
    )
    assert response.status_code == 403


async def test_admin_promotes_and_demotes(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    response = await client.patch(
        f"/members/{world.member_a.user_id}", headers=headers, json={"role": "admin"}
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"

    # Two admins now: admin_a can step down
    response = await client.patch(
        f"/members/{world.admin_a.user_id}", headers=headers, json={"role": "member"}
    )
    assert response.status_code == 200

    # ...and has lost admin rights
    response = await client.patch(
        f"/members/{world.member_a.user_id}", headers=headers, json={"role": "member"}
    )
    assert response.status_code == 403


async def test_admin_cannot_demote_last_admin(client, world: World):
    response = await client.patch(
        f"/members/{world.admin_a.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"role": "member"},
    )
    assert response.status_code == 409


async def test_superadmin_can_demote_last_admin(client, world: World):
    response = await client.patch(
        f"/members/{world.admin_a.user_id}",
        headers=auth(world.superadmin, world.org_a),
        json={"role": "member"},
    )
    assert response.status_code == 200


async def test_change_role_of_non_member(client, world: World):
    response = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"role": "member"},
    )
    assert response.status_code == 404


async def test_concurrent_demotions_keep_one_admin(client, world: World, factory):
    second_admin = world.member_a
    await client.patch(
        f"/members/{second_admin.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"role": "admin"},
    )

    # Each admin demotes the other one at the same time
    responses = await asyncio.gather(
        client.patch(
            f"/members/{second_admin.user_id}",
            headers=auth(world.admin_a, world.org_a),
            json={"role": "member"},
        ),
        client.patch(
            f"/members/{world.admin_a.user_id}",
            headers=auth(second_admin, world.org_a),
            json={"role": "member"},
        ),
    )
    assert sorted(r.status_code for r in responses) == [200, 409]

    members = await client.get("/members", headers=auth(world.superadmin, world.org_a))
    assert [m["role"] for m in members.json()["items"]].count("admin") == 1


# Remove


async def test_member_cannot_remove_members(client, world: World):
    response = await client.delete(
        f"/members/{world.admin_a.user_id}", headers=auth(world.member_a, world.org_a)
    )
    assert response.status_code == 403


async def test_admin_removes_member_and_its_team_memberships(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    team_path = f"/teams/{world.team_a.team_id}/members"
    assert "member@a.example.com" in emails(await client.get(team_path, headers=headers))

    response = await client.delete(f"/members/{world.member_a.user_id}", headers=headers)
    assert response.status_code == 204

    assert emails(await client.get("/members", headers=headers)) == ["admin@a.example.com"]
    assert emails(await client.get(team_path, headers=headers)) == []
    # The account is kept: it just lost access to the organization
    response = await client.get("/users/me", headers=auth(world.member_a))
    assert response.status_code == 200
    response = await client.get("/teams", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 403


async def test_admin_cannot_remove_last_admin(client, world: World):
    response = await client.delete(
        f"/members/{world.admin_a.user_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 409


async def test_superadmin_can_remove_last_admin(client, world: World):
    response = await client.delete(
        f"/members/{world.admin_a.user_id}", headers=auth(world.superadmin, world.org_a)
    )
    assert response.status_code == 204


async def test_remove_non_member(client, world: World):
    response = await client.delete(
        f"/members/{world.admin_b.user_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 404
