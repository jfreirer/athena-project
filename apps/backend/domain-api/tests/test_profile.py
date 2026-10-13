"""The current user's own profile: PATCH /users/me and POST /users/me/password."""

import pytest

from app.modules.memberships.models import MembershipRole
from conftest import PASSWORD, auth


@pytest.fixture
async def me(factory):
    """An active user with a real password, member of one organization."""
    organization = await factory.organization("Org", "org.example.com")
    user = await factory.user("me@org.example.com", with_password=True)
    await factory.membership(user, organization, MembershipRole.MEMBER)
    return user


async def login(client, email: str, password: str) -> int:
    response = await client.post("/auth/token", data={"username": email, "password": password})
    return response.status_code


# Profile


async def test_update_full_name(client, me):
    response = await client.patch("/users/me", headers=auth(me), json={"full_name": "  Ana Ruiz "})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Ana Ruiz"

    # Blank clears it
    response = await client.patch("/users/me", headers=auth(me), json={"full_name": "  "})
    assert response.json()["full_name"] is None


async def test_change_email_requires_current_password(client, me):
    response = await client.patch("/users/me", headers=auth(me), json={"email": "new@org.example.com"})
    assert response.status_code == 422

    response = await client.patch(
        "/users/me",
        headers=auth(me),
        json={"email": "new@org.example.com", "current_password": "wrong-password"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"


async def test_change_email(client, me):
    response = await client.patch(
        "/users/me",
        headers=auth(me),
        json={"email": " New@Org.example.com ", "current_password": PASSWORD},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "new@org.example.com"

    assert await login(client, "new@org.example.com", PASSWORD) == 200
    assert await login(client, "me@org.example.com", PASSWORD) == 401
    # The session survives: the token identifies the user by id, not by email
    assert (await client.get("/users/me", headers=auth(me))).status_code == 200


async def test_same_email_needs_no_password(client, me):
    # Not a change (only casing/spaces differ): nothing to confirm
    response = await client.patch("/users/me", headers=auth(me), json={"email": "ME@org.example.com"})
    assert response.status_code == 200


async def test_email_already_used(client, me, factory):
    await factory.user("taken@org.example.com")
    response = await client.patch(
        "/users/me",
        headers=auth(me),
        json={"email": "taken@org.example.com", "current_password": PASSWORD},
    )
    assert response.status_code == 409


async def test_profile_cannot_change_roles_or_status(client, me):
    response = await client.patch(
        "/users/me",
        headers=auth(me),
        json={"is_superadmin": True, "disabled": True, "full_name": "Ana"},
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["is_superadmin"], body["disabled"], body["full_name"]) == (False, False, "Ana")


async def test_null_email_is_rejected(client, me):
    response = await client.patch("/users/me", headers=auth(me), json={"email": None})
    assert response.status_code == 422


async def test_profile_requires_authentication(client):
    response = await client.patch("/users/me", json={"full_name": "X"})
    assert response.status_code == 401


# Password


async def test_change_password(client, me):
    response = await client.post(
        "/users/me/password",
        headers=auth(me),
        json={"current_password": PASSWORD, "new_password": "a-brand-new-password"},
    )
    assert response.status_code == 204
    assert await login(client, me.email, "a-brand-new-password") == 200
    assert await login(client, me.email, PASSWORD) == 401


async def test_change_password_with_wrong_current_password(client, me):
    response = await client.post(
        "/users/me/password",
        headers=auth(me),
        json={"current_password": "wrong-password", "new_password": "a-brand-new-password"},
    )
    assert response.status_code == 400
    assert await login(client, me.email, PASSWORD) == 200


@pytest.mark.parametrize(
    "new_password",
    ["short", "x" * 129, PASSWORD],  # too short, too long, same as the current one
)
async def test_invalid_new_password(client, me, new_password):
    response = await client.post(
        "/users/me/password",
        headers=auth(me),
        json={"current_password": PASSWORD, "new_password": new_password},
    )
    assert response.status_code == 422
