"""The workflow is fixed and shared by every project: everyone reads it, nobody changes it."""

import pytest

from conftest import Factory, World, auth

from app.modules.projects.models import Project, ProjectRole


@pytest.fixture
async def project(world: World, factory: Factory) -> Project:
    """ATH of org_a: admin_a is project admin."""
    project = await factory.project(world.org_a, "ATH", "Athena", world.admin_a)
    await factory.project_member(project, world.admin_a, ProjectRole.ADMIN)
    return project


def workflow_url(project: Project) -> str:
    return f"/projects/{project.project_id}/workflow"


async def test_workflow_is_the_fixed_one(client, world: World, project):
    body = (
        await client.get(workflow_url(project), headers=auth(world.admin_a, world.org_a))
    ).json()
    assert [(s["name"], s["category"], s["is_initial"]) for s in body["statuses"]] == [
        ("Por hacer", "todo", True),
        ("En curso", "in_progress", False),
        ("En revisión", "in_progress", False),
        ("Hecho", "done", False),
    ]
    # Every status can move to every other one
    assert len(body["transitions"]) == 12


async def test_task_counts_are_of_the_project(client, world: World, project, factory):
    await factory.task(project, "Working", world.admin_a, status="En curso")
    body = (
        await client.get(workflow_url(project), headers=auth(world.admin_a, world.org_a))
    ).json()
    counts = {s["name"]: s["task_count"] for s in body["statuses"]}
    assert (counts["En curso"], counts["Hecho"]) == (1, 0)


async def test_nobody_changes_the_workflow(client, world: World, project):
    url = workflow_url(project)
    headers = auth(world.admin_a, world.org_a)
    status_id = (await client.get(url, headers=headers)).json()["statuses"][0]["status_id"]
    responses = [
        await client.post(f"{url}/statuses", headers=headers, json={"name": "QA", "category": "todo"}),
        await client.patch(f"{url}/statuses/{status_id}", headers=headers, json={"name": "X"}),
        await client.delete(f"{url}/statuses/{status_id}", headers=headers),
        await client.put(f"{url}/statuses/order", headers=headers, json={"status_ids": []}),
        await client.put(f"{url}/transitions", headers=headers, json={"transitions": []}),
    ]
    assert [r.status_code for r in responses] == [404] * 5
