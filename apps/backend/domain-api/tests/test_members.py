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


# Edit name and role


async def test_member_cannot_rename_members(client, world: World):
    response = await client.patch(
        f"/members/{world.admin_a.user_id}",
        headers=auth(world.member_a, world.org_a),
        json={"full_name": "Boss"},
    )
    assert response.status_code == 403


async def test_admin_renames_a_member(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=headers,
        # extra fields are ignored: the email of somebody else's account is not editable
        json={"full_name": "  Maria Lopez  ", "email": "hacked@a.example.com"},
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["full_name"], body["email"], body["role"]) == (
        "Maria Lopez",
        "member@a.example.com",
        "member",
    )

    detail = await client.get(f"/members/{world.member_a.user_id}", headers=headers)
    assert detail.json()["full_name"] == "Maria Lopez"
    listing = await client.get("/members", headers=headers)
    assert {m["full_name"] for m in listing.json()["items"]} >= {"Maria Lopez"}


async def test_blank_name_clears_it(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{world.member_a.user_id}"
    response = await client.patch(url, headers=headers, json={"full_name": "   "})
    assert response.status_code == 200
    assert response.json()["full_name"] is None
    response = await client.patch(url, headers=headers, json={"full_name": None})
    assert response.status_code == 200


async def test_rename_requires_a_valid_name(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{world.member_a.user_id}"
    assert (await client.patch(url, headers=headers, json={"full_name": "x" * 256})).status_code == 422
    assert (await client.patch(url, headers=headers, json={})).status_code == 422


async def test_rename_non_member(client, world: World):
    # admin_b belongs to org_b only
    response = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"full_name": "Intruder"},
    )
    assert response.status_code == 404


async def test_admin_of_another_organization_cannot_rename(client, world: World):
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.admin_b, world.org_b),
        json={"full_name": "Intruder"},
    )
    assert response.status_code == 404
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.admin_b, world.org_a),
        json={"full_name": "Intruder"},
    )
    assert response.status_code == 403


async def test_superadmin_can_rename(client, world: World):
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.superadmin, world.org_a),
        json={"full_name": "Renamed"},
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Renamed"


async def test_the_name_is_the_one_of_the_account_in_every_organization(client, world: World):
    # admin_b is also a member of org_a: renaming him there renames his account everywhere
    await client.post(
        "/members", headers=auth(world.admin_a, world.org_a), json={"email": "admin@b.example.com"}
    )
    response = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"full_name": "Shared Name"},
    )
    assert response.status_code == 200
    me = await client.get("/users/me", headers=auth(world.admin_b, world.org_b))
    assert (me.json()["full_name"], me.json()["email"]) == ("Shared Name", "admin@b.example.com")


async def test_name_and_role_change_together(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=headers,
        json={"full_name": "Maria Lopez", "role": "admin"},
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["full_name"], body["role"], body["email"]) == (
        "Maria Lopez",
        "admin",
        "member@a.example.com",
    )


async def test_only_the_fields_sent_change(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{world.member_a.user_id}"
    before = (await client.get(url, headers=headers)).json()
    after = (await client.patch(url, headers=headers, json={"role": "admin"})).json()
    assert (after["full_name"], after["role"]) == (before["full_name"], "admin")
    after = (await client.patch(url, headers=headers, json={"full_name": "Solo Nombre"})).json()
    assert (after["full_name"], after["role"]) == ("Solo Nombre", "admin")


async def test_an_empty_or_null_update_is_rejected(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{world.member_a.user_id}"
    assert (await client.patch(url, headers=headers, json={})).status_code == 422
    assert (await client.patch(url, headers=headers, json={"role": None})).status_code == 422
    assert (await client.patch(url, headers=headers, json={"role": "owner"})).status_code == 422


async def test_a_refused_role_leaves_the_name_untouched(client, world: World):
    # admin_a is the only admin of org_a: demoting him is refused, and so is the rename
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{world.admin_a.user_id}"
    before = (await client.get(url, headers=headers)).json()
    response = await client.patch(url, headers=headers, json={"role": "member", "full_name": "Nope"})
    assert response.status_code == 409
    after = (await client.get(url, headers=headers)).json()
    assert (after["full_name"], after["role"]) == (before["full_name"], "admin")


async def test_superadmin_edits_name_and_role_in_any_organization(client, world: World):
    # org_b's only admin: the superadmin is not a member of org_b and can still edit him
    headers = auth(world.superadmin, world.org_b)
    response = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=headers,
        json={"full_name": "Renamed By Root", "role": "member"},
    )
    assert response.status_code == 200
    assert (response.json()["full_name"], response.json()["role"]) == ("Renamed By Root", "member")
    # ...and the same in org_a
    response = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.superadmin, world.org_a),
        json={"full_name": "Also Renamed", "role": "admin"},
    )
    assert response.status_code == 200
    assert (response.json()["full_name"], response.json()["role"]) == ("Also Renamed", "admin")


async def test_an_admin_edits_only_the_members_of_its_own_organization(client, world: World):
    own = await client.patch(
        f"/members/{world.member_a.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"full_name": "Own", "role": "admin"},
    )
    assert own.status_code == 200
    # a member of another organization is not found in this one...
    foreign = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=auth(world.admin_a, world.org_a),
        json={"full_name": "Foreign", "role": "member"},
    )
    assert foreign.status_code == 404
    # ...and the admin cannot act inside an organization that is not his
    outside = await client.patch(
        f"/members/{world.admin_b.user_id}",
        headers=auth(world.admin_a, world.org_b),
        json={"full_name": "Foreign", "role": "member"},
    )
    assert outside.status_code == 403
    me = await client.get("/users/me", headers=auth(world.admin_b, world.org_b))
    assert me.json()["full_name"] != "Foreign"


# Superadmin accounts: only a superadmin creates, edits or removes them


async def create_superadmin(client, world: World, email="root2@a.example.com", org=None, user=None):
    return await client.post(
        "/members",
        headers=auth(user or world.superadmin, org or world.org_a),
        json={"email": email, "password": PASSWORD, "is_superadmin": True, "role": "member"},
    )


async def test_superadmin_creates_a_superadmin_account(client, world: World):
    response = await create_superadmin(client, world)
    assert response.status_code == 201
    assert (response.json()["email"], response.json()["is_superadmin"]) == (
        "root2@a.example.com",
        True,
    )
    # the new account really is a superadmin: it enters an organization it does not belong to
    token = await client.post(
        "/auth/token", data={"username": "root2@a.example.com", "password": PASSWORD}
    )
    assert token.status_code == 200
    me = await client.get("/users/me", headers={"Authorization": f"Bearer {token.json()['access_token']}"})
    assert me.json()["is_superadmin"] is True
    org_b = await client.get(
        "/organizations/current",
        headers={
            "Authorization": f"Bearer {token.json()['access_token']}",
            "X-Organization-Id": str(world.org_b.organization_id),
        },
    )
    assert org_b.status_code == 200


async def test_accounts_are_not_superadmins_unless_asked(client, world: World):
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "plain@a.example.com", "password": PASSWORD},
    )
    assert response.status_code == 201
    assert response.json()["is_superadmin"] is False


async def test_admin_cannot_create_a_superadmin_account(client, world: World):
    response = await create_superadmin(client, world, user=world.admin_a)
    assert response.status_code == 403
    # nothing was created: the email is still free
    again = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "root2@a.example.com", "password": PASSWORD},
    )
    assert (again.status_code, again.json()["is_superadmin"]) == (201, False)


async def test_admin_cannot_ask_for_the_flag_on_an_existing_user_either(client, world: World):
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "admin@b.example.com", "is_superadmin": True},
    )
    assert response.status_code == 403


async def test_the_flag_is_ignored_for_an_existing_user(client, world: World):
    # the API never promotes an existing account: admin_b stays a plain user
    response = await client.post(
        "/members",
        headers=auth(world.superadmin, world.org_a),
        json={"email": "admin@b.example.com", "is_superadmin": True},
    )
    assert response.status_code == 201
    assert response.json()["is_superadmin"] is False


async def test_members_expose_whether_they_are_superadmins(client, world: World):
    await create_superadmin(client, world)
    listing = await client.get("/members", headers=auth(world.admin_a, world.org_a))
    flags = {m["email"]: m["is_superadmin"] for m in listing.json()["items"]}
    assert flags["root2@a.example.com"] is True
    assert flags["member@a.example.com"] is False


async def test_admin_cannot_edit_or_remove_a_superadmin(client, world: World):
    created = (await create_superadmin(client, world)).json()
    headers = auth(world.admin_a, world.org_a)
    url = f"/members/{created['user_id']}"
    for body in ({"full_name": "Hacked"}, {"role": "admin"}, {"full_name": "Hacked", "role": "admin"}):
        assert (await client.patch(url, headers=headers, json=body)).status_code == 403
    assert (await client.delete(url, headers=headers)).status_code == 403
    still = (await client.get(url, headers=headers)).json()
    assert (still["full_name"], still["role"], still["is_superadmin"]) == (
        created["full_name"],
        "member",
        True,
    )


async def test_superadmin_edits_and_removes_a_superadmin(client, world: World):
    created = (await create_superadmin(client, world)).json()
    headers = auth(world.superadmin, world.org_a)
    url = f"/members/{created['user_id']}"
    response = await client.patch(url, headers=headers, json={"full_name": "Boss", "role": "admin"})
    assert response.status_code == 200
    assert (response.json()["full_name"], response.json()["role"]) == ("Boss", "admin")
    assert (await client.delete(url, headers=headers)).status_code == 204


async def test_admin_still_manages_everyone_else_in_its_organization(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    response = await client.patch(
        f"/members/{world.member_a.user_id}", headers=headers, json={"full_name": "Fine", "role": "admin"}
    )
    assert response.status_code == 200
    assert (await client.delete(f"/members/{world.member_a.user_id}", headers=headers)).status_code == 204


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
