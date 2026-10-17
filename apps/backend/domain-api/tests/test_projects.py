"""Projects: organization admins create/delete and see everything; the rest is
decided by the role inside the project (admin > member > viewer)."""

import pytest
from sqlalchemy.exc import IntegrityError

from conftest import Factory, World, auth

from app.modules.projects.models import Project, ProjectRole


@pytest.fixture
async def project(world: World, factory: Factory) -> Project:
    """Project ATH of org_a, without members."""
    return await factory.project(world.org_a, "ATH", "Athena", world.admin_a)


# Creation


async def test_admin_creates_project_and_becomes_its_admin(client, world: World):
    headers = auth(world.admin_a, world.org_a)
    response = await client.post(
        "/projects",
        headers=headers,
        json={"key": " ath ", "name": "  Athena ", "description": "  "},
    )
    assert response.status_code == 201
    project = response.json()
    assert (project["key"], project["name"], project["description"]) == ("ATH", "Athena", None)
    assert project["role"] == "admin"
    assert project["created_by"] == project["updated_by"] == str(world.admin_a.user_id)

    members = (await client.get(f"/projects/{project['project_id']}/members", headers=headers)).json()
    assert [(m["email"], m["role"]) for m in members] == [("admin@a.example.com", "admin")]


async def test_superadmin_without_membership_creates_project_without_members(client, world: World):
    headers = auth(world.superadmin, world.org_b)
    response = await client.post("/projects", headers=headers, json={"key": "OPS", "name": "Ops"})
    assert response.status_code == 201
    project = response.json()
    assert project["role"] is None
    assert project["organization_id"] == str(world.org_b.organization_id)

    response = await client.get(f"/projects/{project['project_id']}/members", headers=headers)
    assert response.json() == []


@pytest.mark.parametrize("key", ["A", "1AB", "AB-1", "ÁTH", "ABCDEFGHIJK", ""])
async def test_invalid_keys_are_rejected(client, world: World, key):
    response = await client.post(
        "/projects", headers=auth(world.admin_a, world.org_a), json={"key": key, "name": "X"}
    )
    assert response.status_code == 422


async def test_key_and_name_are_unique_per_organization(client, world: World, project):
    headers = auth(world.admin_a, world.org_a)
    response = await client.post("/projects", headers=headers, json={"key": "ath", "name": "Other"})
    assert response.status_code == 409
    assert "key 'ATH'" in response.json()["detail"]

    response = await client.post("/projects", headers=headers, json={"key": "NEW", "name": "ATHENA"})
    assert response.status_code == 409
    assert "named 'ATHENA'" in response.json()["detail"]

    # Another organization can reuse both
    response = await client.post(
        "/projects", headers=auth(world.admin_b, world.org_b), json={"key": "ATH", "name": "Athena"}
    )
    assert response.status_code == 201


async def test_database_rejects_malformed_keys(world: World, factory: Factory):
    with pytest.raises(IntegrityError):
        await factory.project(world.org_a, "ath", "Lowercase", world.admin_a)


# Visibility


async def test_members_only_see_their_projects(client, world: World, factory: Factory, project):
    other = await factory.project(world.org_a, "WEB", "Website", world.admin_a)
    headers = auth(world.member_a, world.org_a)

    assert (await client.get(f"/projects/{project.project_id}", headers=headers)).status_code == 404
    assert (await client.get(f"/projects/{project.project_id}/members", headers=headers)).status_code == 404
    assert (await client.get("/projects", headers=headers)).json()["total"] == 0

    await factory.project_member(other, world.member_a, ProjectRole.VIEWER)
    body = (await client.get("/projects", headers=headers)).json()
    assert [(p["key"], p["role"], p["member_count"]) for p in body["items"]] == [("WEB", "viewer", 1)]
    response = await client.get(f"/projects/{other.project_id}", headers=headers)
    assert (response.status_code, response.json()["role"]) == (200, "viewer")


async def test_organization_admin_sees_every_project(client, world: World, factory: Factory, project):
    other = await factory.project(world.org_a, "WEB", "website", world.admin_a)  # sorted case-insensitively
    await factory.project(world.org_a, "DATA", "Data", world.admin_a)
    await factory.project_member(other, world.admin_a, ProjectRole.ADMIN)
    await factory.project_member(other, world.member_a)
    headers = auth(world.admin_a, world.org_a)

    body = (await client.get("/projects", headers=headers, params={"page_size": 2})).json()
    assert (body["total"], body["pages"]) == (3, 2)
    assert [(p["name"], p["role"], p["member_count"]) for p in body["items"]] == [
        ("Athena", None, 0),
        ("Data", None, 0),
    ]
    body = (await client.get("/projects", headers=headers, params={"page": 2, "page_size": 2})).json()
    assert [(p["name"], p["role"], p["member_count"]) for p in body["items"]] == [("website", "admin", 2)]

    response = await client.get(f"/projects/{project.project_id}", headers=headers)
    assert (response.status_code, response.json()["role"]) == (200, None)


async def test_projects_stay_isolated_between_organizations(client, world: World, project):
    url = f"/projects/{project.project_id}"
    assert (await client.get(url, headers=auth(world.admin_b, world.org_b))).status_code == 404
    assert (await client.delete(url, headers=auth(world.admin_b, world.org_b))).status_code == 404
    # Not a member of org_a at all
    assert (await client.get(url, headers=auth(world.admin_b, world.org_a))).status_code == 403
    assert (await client.get("/projects", headers=auth(world.admin_b, world.org_b))).json()["total"] == 0


# Permissions by role


@pytest.mark.parametrize(
    "method, path, body",
    [
        ("PATCH", "/projects/{project}", {"name": "Renamed"}),
        ("POST", "/projects/{project}/members", {"user_id": "{admin}"}),
        ("PATCH", "/projects/{project}/members/{member}", {"role": "admin"}),
        ("DELETE", "/projects/{project}/members/{member}", None),
    ],
)
@pytest.mark.parametrize("role", [ProjectRole.VIEWER, ProjectRole.MEMBER])
async def test_project_management_requires_project_admin(
    client, world: World, factory: Factory, project, role, method, path, body
):
    member = await factory.project_member(project, world.member_a, role)
    values = {
        "project": project.project_id,
        "admin": world.admin_a.user_id,
        "member": world.member_a.user_id,
    }
    url = path.format(**values)
    json = {k: v.format(**values) for k, v in body.items()} if body else None

    response = await client.request(method, url, headers=auth(world.member_a, world.org_a), json=json)
    assert response.status_code == 403

    member.role = ProjectRole.ADMIN
    await factory.session.commit()
    response = await client.request(method, url, headers=auth(world.member_a, world.org_a), json=json)
    assert response.status_code < 300


async def test_create_and_delete_require_organization_admin(client, world: World, factory, project):
    await factory.project_member(project, world.member_a, ProjectRole.ADMIN)
    headers = auth(world.member_a, world.org_a)

    response = await client.post("/projects", headers=headers, json={"key": "NEW", "name": "New"})
    assert response.status_code == 403
    response = await client.delete(f"/projects/{project.project_id}", headers=headers)
    assert response.status_code == 403

    response = await client.delete(f"/projects/{project.project_id}", headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 204
    response = await client.get(f"/projects/{project.project_id}", headers=auth(world.admin_a, world.org_a))
    assert response.status_code == 404


# Updates


async def test_update_changes_name_and_description_but_not_key(client, world: World, factory, project):
    await factory.project_member(project, world.member_a, ProjectRole.ADMIN)
    url = f"/projects/{project.project_id}"
    headers = auth(world.member_a, world.org_a)

    response = await client.patch(url, headers=headers, json={"key": "NEW", "name": "Athena 2", "description": "Docs"})
    assert response.status_code == 200
    body = response.json()
    assert (body["key"], body["name"], body["description"], body["role"]) == ("ATH", "Athena 2", "Docs", "admin")
    assert body["updated_by"] == str(world.member_a.user_id)
    assert body["created_by"] == str(world.admin_a.user_id)

    assert (await client.patch(url, headers=headers, json={"name": None})).status_code == 422
    response = await client.patch(url, headers=headers, json={"description": None})
    assert response.json()["description"] is None


async def test_noop_update_keeps_audit(client, world: World, project):
    response = await client.patch(
        f"/projects/{project.project_id}",
        headers=auth(world.superadmin, world.org_a),
        json={"name": "Athena"},
    )
    assert response.status_code == 200
    assert response.json()["updated_by"] == str(world.admin_a.user_id)


async def test_rename_conflicts_with_other_project_only(client, world: World, factory, project):
    await factory.project(world.org_a, "WEB", "Website", world.admin_a)
    url = f"/projects/{project.project_id}"
    headers = auth(world.admin_a, world.org_a)
    assert (await client.patch(url, headers=headers, json={"name": "website"})).status_code == 409
    response = await client.patch(url, headers=headers, json={"name": "ATHENA"})
    assert (response.status_code, response.json()["name"]) == (200, "ATHENA")


# Members


async def test_member_lifecycle(client, world: World, project):
    url = f"/projects/{project.project_id}/members"
    headers = auth(world.admin_a, world.org_a)

    response = await client.post(url, headers=headers, json={"user_id": str(world.member_a.user_id)})
    assert response.status_code == 201
    member = response.json()
    assert (member["email"], member["role"]) == ("member@a.example.com", "member")
    assert member["added_by"] == str(world.admin_a.user_id)

    response = await client.post(url, headers=headers, json={"user_id": str(world.member_a.user_id)})
    assert response.status_code == 409

    response = await client.patch(f"{url}/{world.member_a.user_id}", headers=headers, json={"role": "viewer"})
    assert (response.status_code, response.json()["role"]) == (200, "viewer")
    response = await client.patch(f"{url}/{world.member_a.user_id}", headers=headers, json={"role": "owner"})
    assert response.status_code == 422

    assert (await client.delete(f"{url}/{world.member_a.user_id}", headers=headers)).status_code == 204
    assert (await client.delete(f"{url}/{world.member_a.user_id}", headers=headers)).status_code == 404
    response = await client.patch(f"{url}/{world.member_a.user_id}", headers=headers, json={"role": "admin"})
    assert response.status_code == 404


@pytest.mark.parametrize("user", ["outsider", "admin_b", "superadmin"])
async def test_project_members_must_belong_to_the_organization(client, world: World, project, user):
    response = await client.post(
        f"/projects/{project.project_id}/members",
        headers=auth(world.admin_a, world.org_a),
        json={"user_id": str(getattr(world, user).user_id)},
    )
    assert response.status_code == 422


async def test_leaving_the_organization_removes_project_memberships(client, world: World, factory, project):
    await factory.project_member(project, world.member_a)
    headers = auth(world.admin_a, world.org_a)

    assert (await client.delete(f"/members/{world.member_a.user_id}", headers=headers)).status_code == 204
    response = await client.get(f"/projects/{project.project_id}/members", headers=headers)
    assert response.json() == []
