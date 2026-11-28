"""Organization management: update (admin), create and delete (superadmin)."""

import uuid

from conftest import World, auth


# Update the active organization


async def test_member_cannot_update_organization(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.member_a, world.org_a), json={"name": "X"}
    )
    assert response.status_code == 403


async def test_admin_updates_own_organization(client, world: World):
    response = await client.patch(
        "/organizations/current",
        headers=auth(world.admin_a, world.org_a),
        json={"name": "  Org A Renamed ", "description": " Equipo de A "},
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["name"], body["description"], body["role"]) == (
        "Org A Renamed",
        "Equipo de A",
        "admin",
    )


async def test_admin_cannot_update_foreign_organization(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.admin_a, world.org_b), json={"name": "X"}
    )
    assert response.status_code == 403


async def test_superadmin_updates_any_organization(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.superadmin, world.org_b), json={"description": ""}
    )
    assert response.status_code == 200
    assert response.json()["description"] is None


async def test_update_rejects_name_in_use(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.admin_a, world.org_a), json={"name": "ORG B"}
    )
    assert response.status_code == 409


async def test_update_keeps_own_name_with_other_case(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.admin_a, world.org_a), json={"name": "ORG A"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "ORG A"


async def test_update_rejects_null_name(client, world: World):
    response = await client.patch(
        "/organizations/current", headers=auth(world.admin_a, world.org_a), json={"name": None}
    )
    assert response.status_code == 422


# Create


async def test_only_superadmin_creates_organizations(client, world: World):
    for user in (world.admin_a, world.member_a, world.outsider):
        response = await client.post("/organizations", headers=auth(user), json={"name": "New"})
        assert response.status_code == 403, user.email

    response = await client.post(
        "/organizations",
        headers=auth(world.superadmin),
        json={"name": "New", "description": "Nueva organización"},
    )
    assert response.status_code == 201
    assert response.json()["description"] == "Nueva organización"


async def test_create_rejects_name_in_use(client, world: World):
    response = await client.post(
        "/organizations", headers=auth(world.superadmin), json={"name": " org a "}
    )
    assert response.status_code == 409


async def test_superadmin_bootstraps_new_organization_admin(client, world: World):
    created = await client.post("/organizations", headers=auth(world.superadmin), json={"name": "New"})
    org_id = created.json()["organization_id"]

    response = await client.post(
        "/members",
        headers=auth(world.superadmin, uuid.UUID(org_id)),
        json={"email": world.admin_b.email, "role": "admin"},
    )
    assert response.status_code == 201

    # The new admin can now manage it
    response = await client.patch(
        "/organizations/current", headers=auth(world.admin_b, uuid.UUID(org_id)), json={"name": "Ok"}
    )
    assert response.status_code == 200


# Delete


async def test_only_superadmin_deletes_organizations(client, world: World):
    response = await client.delete(
        f"/organizations/{world.org_a.organization_id}", headers=auth(world.admin_a, world.org_a)
    )
    assert response.status_code == 403


async def test_delete_is_blocked_while_organization_has_data(client, world: World):
    response = await client.delete(
        f"/organizations/{world.org_a.organization_id}", headers=auth(world.superadmin)
    )
    assert response.status_code == 409
    # Still there
    response = await client.get("/organizations/current", headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 200


async def test_superadmin_deletes_empty_organization(client, world: World):
    created = await client.post("/organizations", headers=auth(world.superadmin), json={"name": "Tmp"})
    org_id = created.json()["organization_id"]

    response = await client.delete(f"/organizations/{org_id}", headers=auth(world.superadmin))
    assert response.status_code == 204

    response = await client.delete(f"/organizations/{org_id}", headers=auth(world.superadmin))
    assert response.status_code == 404


# Paginated listing (platform administration)


async def test_only_superadmin_lists_all_organizations_paginated(client, world: World):
    for user in (world.admin_a, world.member_a, world.outsider):
        response = await client.get("/organizations/all", headers=auth(user))
        assert response.status_code == 403, user.email


async def test_all_organizations_are_paginated_with_member_counts(client, world: World, factory):
    await factory.organization("org c")  # sorted case-insensitively, no members
    await factory.membership(world.superadmin, world.org_b, "admin")
    headers = auth(world.superadmin)

    body = (await client.get("/organizations/all", headers=headers, params={"page_size": 2})).json()
    assert (body["total"], body["pages"]) == (3, 2)
    assert [(o["name"], o["role"], o["member_count"]) for o in body["items"]] == [
        ("Org A", None, 2),
        ("Org B", "admin", 2),
    ]

    body = (
        await client.get("/organizations/all", headers=headers, params={"page": 2, "page_size": 2})
    ).json()
    assert [(o["name"], o["member_count"]) for o in body["items"]] == [("org c", 0)]


async def test_full_list_is_not_paginated(client, world: World, factory):
    # The organization switcher needs every organization at once
    for index in range(25):
        await factory.organization(f"Extra {index:02d}")
    response = await client.get("/organizations", headers=auth(world.superadmin))
    assert len(response.json()) == 27
