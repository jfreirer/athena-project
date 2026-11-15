"""Who can enter which organization, and what ``/users/me`` and ``/organizations`` show."""

import uuid

from conftest import World, auth


async def test_me_exposes_platform_role(client, world: World):
    response = await client.get("/users/me", headers=auth(world.superadmin))
    assert response.status_code == 200
    assert response.json()["is_superadmin"] is True

    response = await client.get("/users/me", headers=auth(world.admin_a))
    assert response.json()["is_superadmin"] is False


async def test_user_lists_only_its_organizations(client, world: World):
    response = await client.get("/organizations", headers=auth(world.member_a))
    assert response.status_code == 200
    assert [(o["name"], o["role"]) for o in response.json()] == [("Org A", "member")]


async def test_user_without_memberships_lists_nothing(client, world: World):
    response = await client.get("/organizations", headers=auth(world.outsider))
    assert response.status_code == 200
    assert response.json() == []


async def test_superadmin_lists_every_organization(client, world: World, factory):
    await factory.membership(world.superadmin, world.org_b, "admin")
    response = await client.get("/organizations", headers=auth(world.superadmin))
    assert response.status_code == 200
    # role is null where the superadmin is not a member
    assert [(o["name"], o["role"]) for o in response.json()] == [("Org A", None), ("Org B", "admin")]


async def test_member_enters_own_organization(client, world: World):
    response = await client.get("/organizations/current", headers=auth(world.member_a, world.org_a))
    assert response.status_code == 200
    assert response.json()["role"] == "member"


async def test_user_cannot_enter_foreign_organization(client, world: World):
    response = await client.get("/organizations/current", headers=auth(world.admin_a, world.org_b))
    assert response.status_code == 403


async def test_unknown_organization_is_403_for_regular_users(client, world: World):
    # Same answer as "exists but not yours": no tenant enumeration
    response = await client.get("/organizations/current", headers=auth(world.admin_a, uuid.uuid4()))
    assert response.status_code == 403


async def test_superadmin_enters_any_organization(client, world: World):
    response = await client.get("/organizations/current", headers=auth(world.superadmin, world.org_b))
    assert response.status_code == 200
    assert response.json()["name"] == "Org B"
    assert response.json()["role"] is None


async def test_superadmin_gets_404_for_unknown_organization(client, world: World):
    response = await client.get("/organizations/current", headers=auth(world.superadmin, uuid.uuid4()))
    assert response.status_code == 404


async def test_missing_tenant_header(client, world: World):
    response = await client.get("/teams", headers=auth(world.superadmin))
    assert response.status_code == 400


async def test_disabled_superadmin_is_rejected(client, factory, world: World):
    disabled = await factory.user("old-root@platform.example.com", superadmin=True, disabled=True)
    response = await client.get("/organizations/current", headers=auth(disabled, world.org_a))
    assert response.status_code == 400


async def test_an_organization_admin_cannot_create_a_superadmin_through_the_api(client, world: World):
    # Only a superadmin may ask for the platform role: an admin gets 403 and nothing is created
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "new@a.example.com", "password": "a-long-password", "is_superadmin": True},
    )
    assert response.status_code == 403
    login = await client.post(
        "/auth/token", data={"username": "new@a.example.com", "password": "a-long-password"}
    )
    assert login.status_code == 401

    # Without the flag the same admin creates an ordinary account
    response = await client.post(
        "/members",
        headers=auth(world.admin_a, world.org_a),
        json={"email": "new@a.example.com", "password": "a-long-password"},
    )
    assert response.status_code == 201
    token = (
        await client.post(
            "/auth/token", data={"username": "new@a.example.com", "password": "a-long-password"}
        )
    ).json()["access_token"]
    me = await client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["is_superadmin"] is False
