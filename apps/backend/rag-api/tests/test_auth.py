"""Authentication and permissions of rag-api: same answers as domain-api.

The cases mirror the permission tests of domain-api (superadmin without
membership, organization admin without project role, viewer, member without
project role, other organizations, disabled users, invalid tokens). The routes
below only exist in the tests: they expose each dependency.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.modules.auth.dependencies import (
    AccessibleProjectIds,
    AdminTenant,
    CurrentTenant,
    CurrentUser,
    ProjectAdmin,
    ProjectContributor,
    ProjectViewer,
)
from tests.helpers import (
    add_membership,
    add_project_member,
    create_organization,
    create_project,
    create_user,
)

routes_app = FastAPI()


@routes_app.get("/me")
async def me(user: CurrentUser):
    return {"user_id": str(user.user_id)}


@routes_app.get("/tenant")
async def tenant(context: CurrentTenant):
    return {"role": context.role}


@routes_app.get("/tenant/admin")
async def tenant_admin(context: AdminTenant):
    return {"role": context.role}


@routes_app.get("/tenant/projects")
async def tenant_projects(project_ids: AccessibleProjectIds):
    return sorted(str(project_id) for project_id in project_ids)


@routes_app.get("/projects/{project_id}/view")
async def project_view(context: ProjectViewer):
    return {"role": context.role}


@routes_app.get("/projects/{project_id}/contribute")
async def project_contribute(context: ProjectContributor):
    return {"role": context.role}


@routes_app.get("/projects/{project_id}/admin")
async def project_admin(context: ProjectAdmin):
    return {"role": context.role}


def token_for(user_id, *, expires_in: timedelta = timedelta(minutes=5), **overrides) -> str:
    now = datetime.now(UTC)
    claims = {"sub": str(user_id), "iat": now, "exp": now + expires_in, **overrides}
    claims = {key: value for key, value in claims.items() if value is not None}
    return jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    other_organization_id: uuid.UUID
    project_id: uuid.UUID
    other_project_id: uuid.UUID  # same organization, nobody is a member
    foreign_project_id: uuid.UUID  # another organization
    admin: uuid.UUID  # organization admin, no project role
    member: uuid.UUID  # organization member (Project Manager), no project role
    miembro: uuid.UUID  # organization contributor ("Miembro"), no project role
    viewer: uuid.UUID  # organization contributor, viewer of the project
    contributor: uuid.UUID
    project_admin: uuid.UUID
    superadmin: uuid.UUID  # no membership anywhere
    outsider: uuid.UUID  # member of the other organization only
    disabled: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db, "Acme")
    other_organization_id = await create_organization(db, "Other")
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    foreign_project_id = await create_project(db, other_organization_id, "FOR")

    users = {}
    for name in (
        "admin",
        "member",
        "miembro",
        "viewer",
        "contributor",
        "project_admin",
        "outsider",
    ):
        users[name] = await create_user(db, f"{name}@acme.test")
    users["superadmin"] = await create_user(db, "root@acme.test", is_superadmin=True)
    users["disabled"] = await create_user(db, "off@acme.test", disabled=True)

    await add_membership(db, users["admin"], organization_id, "admin")
    for name in ("member", "contributor", "project_admin", "disabled"):
        await add_membership(db, users[name], organization_id, "member")
    for name in ("miembro", "viewer"):
        await add_membership(db, users[name], organization_id, "contributor")
    await add_membership(db, users["outsider"], other_organization_id, "admin")
    await add_project_member(db, project_id, users["viewer"], organization_id, "viewer")
    await add_project_member(db, project_id, users["contributor"], organization_id, "member")
    await add_project_member(db, project_id, users["project_admin"], organization_id, "admin")
    await db.commit()
    return World(
        organization_id,
        other_organization_id,
        project_id,
        other_project_id,
        foreign_project_id,
        **users,
    )


@pytest.fixture
async def client(db):
    async with AsyncClient(transport=ASGITransport(app=routes_app), base_url="http://test") as c:
        yield c


def headers(user_id, organization_id=None, **token_options) -> dict[str, str]:
    result = {"Authorization": f"Bearer {token_for(user_id, **token_options)}"}
    if organization_id is not None:
        result["X-Organization-Id"] = str(organization_id)
    return result


# TOKEN AND USER


async def test_valid_token(client, world):
    response = await client.get("/me", headers=headers(world.member))
    assert response.status_code == 200
    assert response.json() == {"user_id": str(world.member)}


async def test_without_token(client, world):
    assert (await client.get("/me")).status_code == 401


@pytest.mark.parametrize(
    "token_options",
    [
        {"expires_in": timedelta(seconds=-1)},  # expired
        {"iat": None},  # missing required claim
        {"sub": "not-a-uuid"},
    ],
)
async def test_invalid_tokens(client, world, token_options):
    response = await client.get("/me", headers=headers(world.member, **token_options))
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


async def test_token_signed_with_another_key(client, world):
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(world.member), "iat": now, "exp": now + timedelta(minutes=5)},
        "another-secret-key-of-at-least-32-characters",
        algorithm="HS256",
    )
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_token_of_a_user_that_no_longer_exists(client, world):
    response = await client.get("/me", headers=headers(uuid.uuid4()))
    assert response.status_code == 401


async def test_disabled_user(client, world):
    response = await client.get("/me", headers=headers(world.disabled))
    assert response.status_code == 400
    assert response.json()["detail"] == "Inactive user"


# ORGANIZATION


@pytest.mark.parametrize("organization_header", [None, "not-a-uuid"])
async def test_missing_or_invalid_organization_header(client, world, organization_header):
    request_headers = headers(world.member)
    if organization_header is not None:
        request_headers["X-Organization-Id"] = organization_header
    assert (await client.get("/tenant", headers=request_headers)).status_code == 400


async def test_the_tenant_reports_the_contributor_role(client, world):
    response = await client.get("/tenant", headers=headers(world.miembro, world.organization_id))
    assert response.json() == {"role": "contributor"}


async def test_member_of_the_organization(client, world):
    response = await client.get("/tenant", headers=headers(world.member, world.organization_id))
    assert response.json() == {"role": "member"}


async def test_not_a_member_of_the_organization(client, world):
    response = await client.get("/tenant", headers=headers(world.outsider, world.organization_id))
    assert response.status_code == 403


async def test_not_a_member_of_an_organization_that_does_not_exist(client, world):
    # Same answer as for an existing one (no tenant enumeration)
    response = await client.get("/tenant", headers=headers(world.outsider, uuid.uuid4()))
    assert response.status_code == 403


async def test_superadmin_without_membership(client, world):
    response = await client.get(
        "/tenant/admin", headers=headers(world.superadmin, world.organization_id)
    )
    assert response.status_code == 200
    assert response.json() == {"role": None}


async def test_superadmin_in_an_organization_that_does_not_exist(client, world):
    response = await client.get("/tenant", headers=headers(world.superadmin, uuid.uuid4()))
    assert response.status_code == 404


@pytest.mark.parametrize(("user", "expected"), [("admin", 200), ("member", 403)])
async def test_admin_tenant(client, world, user, expected):
    response = await client.get(
        "/tenant/admin", headers=headers(getattr(world, user), world.organization_id)
    )
    assert response.status_code == expected


# PROJECTS

PROJECT_CASES = [
    # (user, view, contribute, admin)
    ("viewer", 200, 403, 403),
    ("contributor", 200, 200, 403),
    ("project_admin", 200, 200, 200),
    ("admin", 200, 200, 200),  # organization admin without project role
    ("superadmin", 200, 200, 200),  # without membership
    # a Project Manager sees every project (as a viewer) and works only where it has a role
    ("member", 200, 403, 403),
    ("miembro", 404, 404, 404),  # organization contributor without project role
]


@pytest.mark.parametrize(("user", "view", "contribute", "admin"), PROJECT_CASES)
async def test_project_roles(client, world, user, view, contribute, admin):
    request_headers = headers(getattr(world, user), world.organization_id)
    base = f"/projects/{world.project_id}"
    assert (await client.get(f"{base}/view", headers=request_headers)).status_code == view
    assert (
        await client.get(f"{base}/contribute", headers=request_headers)
    ).status_code == contribute
    assert (await client.get(f"{base}/admin", headers=request_headers)).status_code == admin


async def test_project_role_is_returned(client, world):
    response = await client.get(
        f"/projects/{world.project_id}/view",
        headers=headers(world.contributor, world.organization_id),
    )
    assert response.json() == {"role": "member"}


@pytest.mark.parametrize("project", ["foreign_project_id", "random"])
async def test_project_of_another_organization_or_missing(client, world, project):
    project_id = uuid.uuid4() if project == "random" else getattr(world, project)
    response = await client.get(
        f"/projects/{project_id}/view", headers=headers(world.admin, world.organization_id)
    )
    assert response.status_code == 404


# ACCESSIBLE PROJECTS (filter of every search)


@pytest.mark.parametrize(
    ("user", "expected"),
    [
        ("admin", ["project_id", "other_project_id"]),
        ("superadmin", ["project_id", "other_project_id"]),
        ("viewer", ["project_id"]),
        ("member", ["project_id", "other_project_id"]),  # the Project Manager sees every project
        ("miembro", []),
    ],
)
async def test_accessible_projects(client, world, user, expected):
    response = await client.get(
        "/tenant/projects", headers=headers(getattr(world, user), world.organization_id)
    )
    assert response.json() == sorted(str(getattr(world, name)) for name in expected)
