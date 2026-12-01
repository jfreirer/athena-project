"""Index administration: what is indexed and what is not, reindexing and exclusions
(organization admins only)."""

import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.storage import LocalStorage, get_storage
from app.main import app
from app.modules.indexing import jobs
from app.modules.indexing.ingest import process_document_job
from app.modules.indexing.models import Chunk, IndexExclusion
from app.modules.indexing.sync import poll_core, process_sync_jobs
from tests.fakes import FakeEmbedder, pdf_with_pages
from tests.helpers import (
    add_membership,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
    insert_returning,
)

WORKER = "test-worker"


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    admin: uuid.UUID
    member: uuid.UUID
    project_id: uuid.UUID
    other_project_id: uuid.UUID
    task_id: uuid.UUID
    other_task_id: uuid.UUID
    comment_id: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    admin = await create_user(db, "ana@acme.test")
    member = await create_user(db, "mario@acme.test")
    await add_membership(db, admin, organization_id, "admin")
    await add_membership(db, member, organization_id, "member")
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    task_id = await create_task(db, organization_id, project_id)
    other_task_id = await create_task(db, organization_id, other_project_id)
    comment_id = await insert_returning(
        db,
        "INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body)"
        " VALUES (:org, :project, :task, :author, 'Un comentario') RETURNING comment_id",
        org=organization_id,
        project=project_id,
        task=task_id,
        author=admin,
    )
    await db.commit()
    return World(
        organization_id, admin, member, project_id, other_project_id, task_id, other_task_id,
        comment_id,
    )


@pytest.fixture
def storage(tmp_path) -> LocalStorage:
    storage = LocalStorage(tmp_path, public_url="http://test", signing_key=b"k" * 32)
    app.dependency_overrides[get_storage] = lambda: storage
    yield storage
    app.dependency_overrides.clear()


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
async def api(db, storage):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def sync(db, embedder) -> None:
    await poll_core(db)
    while claimed := await jobs.claim_jobs(db, worker=WORKER, limit=50, documents=False):
        await process_sync_jobs(db, embedder, claimed)


async def run_documents(db, storage, embedder) -> None:
    for job in await jobs.claim_jobs(db, worker=WORKER, limit=10, documents=True):
        await process_document_job(db, storage, embedder, job)


def headers(world: World, user: uuid.UUID | None = None) -> dict[str, str]:
    return auth_headers(user or world.admin, world.organization_id)


async def overview(api, world) -> dict:
    response = await api.get("/indexing/overview", headers=headers(world))
    assert response.status_code == 200, response.text
    return {item["source_type"]: item for item in response.json()["types"]}


async def items(api, world, source_type: str, **params) -> list[dict]:
    response = await api.get(
        "/indexing/items", params={"source_type": source_type, **params}, headers=headers(world)
    )
    assert response.status_code == 200, response.text
    return response.json()["items"]


async def upload_document(api, world, project_id: uuid.UUID | None = None) -> str:
    fields = {"scope": "project", "project_id": str(project_id)} if project_id else {"scope": "organization"}
    response = await api.post(
        "/documents",
        data=fields,
        files={"file": ("manual.pdf", pdf_with_pages("Manual de vacaciones"), "application/pdf")},
        headers=headers(world),
    )
    assert response.status_code == 201, response.text
    return response.json()["document_id"]


# PERMISSIONS


async def test_only_admins_can_use_it(api, world):
    for method, path, body in [
        ("GET", "/indexing/overview", None),
        ("GET", "/indexing/items?source_type=task", None),
        ("POST", "/indexing/reindex-pending", {}),
        ("POST", "/indexing/exclusions", {"scope": "task", "source_id": str(world.task_id)}),
    ]:
        response = await api.request(method, path, json=body, headers=headers(world, world.member))
        assert response.status_code == 403, (method, path, response.text)


async def test_other_organizations_are_not_visible(api, db, world):
    other_org = await create_organization(db, "Otra")
    other_admin = await create_user(db, "otra@otra.test")
    await add_membership(db, other_admin, other_org, "admin")
    other_project = await create_project(db, other_org, "ZZZ")
    await create_task(db, other_org, other_project)
    await db.commit()

    summary = await overview(api, world)
    assert summary["project"]["total"] == 2
    assert summary["task"]["total"] == 2

    hidden = await api.post(
        "/indexing/exclusions",
        json={"scope": "project", "source_id": str(other_project)},
        headers=headers(world),
    )
    assert hidden.status_code == 404


# STATE


async def test_overview_follows_the_index(api, db, world, embedder):
    before = await overview(api, world)
    assert before["task"] == {
        "source_type": "task", "total": 2, "indexed": 0, "pending": 0, "failed": 0,
        "not_indexed": 2, "excluded": 0,
    }
    assert before["comment"]["not_indexed"] == 1

    await sync(db, embedder)

    after = await overview(api, world)
    assert after["task"]["indexed"] == 2
    assert after["project"]["indexed"] == 2
    assert after["comment"]["indexed"] == 1
    assert after["task"]["not_indexed"] == 0


async def test_list_items_filters_and_searches(api, db, world, embedder):
    await sync(db, embedder)
    await db.execute(
        text("UPDATE core.tasks SET title = 'Pagos con tarjeta' WHERE task_id = :id"),
        {"id": world.task_id},
    )
    await db.commit()

    everything = await items(api, world, "task")
    assert len(everything) == 2
    assert all(item["status"] == "indexed" and item["chunk_count"] >= 1 for item in everything)

    found = await items(api, world, "task", search="tarjeta")
    assert [item["item_id"] for item in found] == [str(world.task_id)]
    assert found[0]["project_key"] == "ATH"
    assert found[0]["task_identifier"] == "ATH-1"
    assert not found[0]["title"].startswith("ATH-1")

    assert await items(api, world, "task", status="failed") == []
    comments = await items(api, world, "comment")
    assert comments[0]["title"] == "Un comentario"
    assert comments[0]["task_identifier"] == "ATH-1"
    assert comments[0]["project_key"] == "ATH"


async def test_documents_tell_their_project_and_task_by_code(api, world, storage):
    organization = await upload_document(api, world)
    in_project = await upload_document(api, world, world.project_id)
    response = await api.post(
        "/documents",
        data={"scope": "task", "task_id": str(world.other_task_id)},
        files={"file": ("tarea.pdf", pdf_with_pages("De una tarea"), "application/pdf")},
        headers=headers(world),
    )
    assert response.status_code == 201, response.text
    in_task = response.json()["document_id"]

    documents = {item["item_id"]: item for item in await items(api, world, "document")}
    codes = lambda document_id: (  # noqa: E731
        documents[document_id]["project_key"],
        documents[document_id]["task_identifier"],
    )
    # Organization: neither; project: its key; task: the key of its project and the task code
    assert codes(organization) == (None, None)
    assert codes(in_project) == ("ATH", None)
    assert codes(in_task) == ("OPS", "OPS-1")

    # The codes are searchable too
    for term, expected in (("ATH", {in_project}), ("OPS-1", {in_task}), ("ops", {in_task})):
        found = await items(api, world, "document", search=term)
        assert {item["item_id"] for item in found} == expected, term

    # Every type together keeps working (the columns line up in the UNION)
    everything = await api.get("/indexing/items", params={"page_size": 100}, headers=headers(world))
    by_id = {item["item_id"]: item for item in everything.json()["items"]}
    assert by_id[str(world.task_id)]["project_key"] == "ATH"
    assert by_id[str(world.task_id)]["task_identifier"] == "ATH-1"
    assert by_id[str(world.comment_id)]["task_identifier"] == "ATH-1"
    assert by_id[str(world.project_id)]["task_identifier"] is None


async def test_list_can_be_sorted(api, db, world, embedder):
    await sync(db, embedder)
    # One failed item, to tell the status order apart
    await db.execute(
        text(
            "INSERT INTO rag.ingestion_jobs (organization_id, source_type, kind, status, project_id)"
            " VALUES (:o, 'project', 'sync', 'failed', :p)"
        ),
        {"o": world.organization_id, "p": world.project_id},
    )
    await db.commit()

    async def listed(**params) -> list[dict]:
        response = await api.get(
            "/indexing/items", params={"page_size": 100, **params}, headers=headers(world)
        )
        assert response.status_code == 200, response.text
        return response.json()["items"]

    default = await listed()
    titles = [item["title"] for item in default]
    # By title, in either direction (case-insensitive), the same items every time
    ascending = [item["title"] for item in await listed(sort="title")]
    assert ascending == sorted(titles, key=str.lower)
    assert [item["title"] for item in await listed(sort="title", order="desc")] == ascending[::-1]

    # Status: what failed first, then queued, not indexed, indexed and excluded
    by_status = [item["status"] for item in await listed(sort="status")]
    assert by_status[0] == "failed"
    rank = {"failed": 0, "pending": 1, "not_indexed": 2, "indexed": 3, "excluded": 4}
    assert [rank[value] for value in by_status] == sorted(rank[value] for value in by_status)

    # Type, scope, chunks and last indexing
    types = [item["source_type"] for item in await listed(sort="type")]
    assert types == sorted(types)
    chunks = [item["chunk_count"] for item in await listed(sort="chunks", order="desc")]
    assert chunks == sorted(chunks, reverse=True)
    scopes = [item["project_key"] for item in await listed(sort="scope")]
    present = [value for value in scopes if value is not None]
    assert present == sorted(present)
    indexed = [item["indexed_at"] for item in await listed(sort="indexed_at", order="desc")]
    dated = [value for value in indexed if value is not None]
    assert dated == sorted(dated, reverse=True)
    # What has no value goes last in both directions
    assert indexed[len(dated) :] == [None] * (len(indexed) - len(dated))

    # Pages follow the order and do not repeat items
    first = await listed(sort="title", page=1, page_size=2)
    second = await listed(sort="title", page=2, page_size=2)
    assert [item["title"] for item in first + second] == ascending[:4]

    # It combines with the filters, and an unknown field is rejected
    only_tasks = await listed(sort="title", source_type="task")
    assert {item["source_type"] for item in only_tasks} == {"task"}
    response = await api.get("/indexing/items", params={"sort": "nope"}, headers=headers(world))
    assert response.status_code == 422


async def test_list_every_type_together(api, db, world, embedder):
    await sync(db, embedder)
    response = await api.get("/indexing/items", params={"page_size": 100}, headers=headers(world))
    assert response.status_code == 200, response.text
    data = response.json()
    by_type: dict[str, int] = {}
    for item in data["items"]:
        by_type[item["source_type"]] = by_type.get(item["source_type"], 0) + 1
    # 2 projects, 2 tasks, 1 comment (no history: there are no events)
    assert by_type == {"project": 2, "task": 2, "comment": 1}
    assert data["total"] == 5

    # The status filter and the search work across types
    await api.post(
        "/indexing/exclusions",
        json={"scope": "task", "source_id": str(world.task_id)},
        headers=headers(world),
    )
    excluded = await api.get("/indexing/items", params={"status": "excluded"}, headers=headers(world))
    assert {(i["source_type"], i["task_identifier"]) for i in excluded.json()["items"]} == {
        ("task", "ATH-1"),
        ("comment", "ATH-1"),
    }
    found = await api.get("/indexing/items", params={"search": "ATH"}, headers=headers(world))
    assert {i["source_type"] for i in found.json()["items"]} >= {"project", "task"}


async def test_pending_and_failed_jobs_show_in_the_state(api, db, world, embedder):
    await poll_core(db)  # queued, not processed
    queued = await overview(api, world)
    assert queued["task"]["pending"] == 2

    [claimed, *_] = await jobs.claim_jobs(db, worker=WORKER, limit=1, documents=False)
    await jobs.fail_job(db, claimed, "Gemini no responde", retryable=False)

    failed = [
        item
        for source_type in ("project", "task", "comment", "task_history")
        for item in await items(api, world, source_type, status="failed")
    ]
    # Exactly the item of the claimed job failed, with its error
    assert len(failed) == 1
    assert failed[0]["last_error"] == "Gemini no responde"
    assert (await api.get("/indexing/overview", headers=headers(world))).json()["failed_jobs"] == 1


# REINDEX


async def test_reindex_pending_queues_what_is_missing(api, db, world, embedder):
    queued = await api.post("/indexing/reindex-pending", json={}, headers=headers(world))
    assert queued.status_code == 200
    # 2 projects, 2 tasks, 1 comment (no history: there are no events)
    assert queued.json()["queued"] == 5

    await sync(db, embedder)
    again = await api.post("/indexing/reindex-pending", json={}, headers=headers(world))
    assert again.json() == {"queued": 0}


async def test_reindex_one_item(api, db, world, embedder):
    await sync(db, embedder)
    response = await api.post(
        "/indexing/reindex",
        json={"source_type": "task", "item_id": str(world.task_id)},
        headers=headers(world),
    )
    assert response.status_code == 200
    assert response.json() == {"queued": 1}
    assert (await overview(api, world))["task"]["pending"] == 1

    missing = await api.post(
        "/indexing/reindex",
        json={"source_type": "task", "item_id": str(uuid.uuid4())},
        headers=headers(world),
    )
    assert missing.status_code == 404


async def test_reindex_selected_items(api, db, world, embedder):
    await sync(db, embedder)
    await api.post(
        "/indexing/exclusions",
        json={"scope": "task", "source_id": str(world.other_task_id)},
        headers=headers(world),
    )
    selection = [
        {"source_type": "task", "item_id": str(world.task_id)},
        {"source_type": "task", "item_id": str(world.other_task_id)},  # excluded
        {"source_type": "project", "item_id": str(world.project_id)},
        {"source_type": "comment", "item_id": str(uuid.uuid4())},  # does not exist
    ]
    response = await api.post(
        "/indexing/reindex-batch", json={"items": selection}, headers=headers(world)
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"queued": 2, "skipped": 2}
    summary = await overview(api, world)
    assert summary["task"]["pending"] == 1 and summary["project"]["pending"] == 1

    # The same selection again: what is already queued is skipped too
    again = await api.post(
        "/indexing/reindex-batch", json={"items": selection}, headers=headers(world)
    )
    assert again.json() == {"queued": 0, "skipped": 4}

    assert (
        await api.post("/indexing/reindex-batch", json={"items": []}, headers=headers(world))
    ).status_code == 422
    forbidden = await api.post(
        "/indexing/reindex-batch", json={"items": selection}, headers=headers(world, world.member)
    )
    assert forbidden.status_code == 403


async def test_reindex_a_document(api, db, world, storage, embedder):
    document_id = await upload_document(api, world)
    # Uploaded documents are not indexed by themselves: they wait for an admin
    assert (await items(api, world, "document"))[0]["status"] == "not_indexed"
    await run_documents(db, storage, embedder)
    assert (await items(api, world, "document"))[0]["status"] == "not_indexed"

    queued = await api.post(
        "/indexing/reindex",
        json={"source_type": "document", "item_id": document_id},
        headers=headers(world),
    )
    assert queued.json() == {"queued": 1}
    assert (await items(api, world, "document"))[0]["status"] == "pending"
    # A second click does not queue it again
    again = await api.post(
        "/indexing/reindex",
        json={"source_type": "document", "item_id": document_id},
        headers=headers(world),
    )
    assert again.json() == {"queued": 0}

    await run_documents(db, storage, embedder)
    assert (await items(api, world, "document"))[0]["status"] == "indexed"

    # A new version of an indexed document is indexed again without asking
    response = await api.post(
        f"/documents/{document_id}/versions",
        files={"file": ("manual.pdf", pdf_with_pages("Manual nuevo"), "application/pdf")},
        headers=headers(world),
    )
    assert response.json()["current_version"]["status"] == "pending"
    await run_documents(db, storage, embedder)
    assert (await items(api, world, "document"))[0]["status"] == "indexed"


async def test_pending_documents_are_indexed_with_the_rest(api, db, world, storage, embedder):
    await upload_document(api, world)
    queued = await api.post("/indexing/reindex-pending", json={}, headers=headers(world))
    # 2 projects, 2 tasks, 1 comment and the document
    assert queued.json() == {"queued": 6}
    await run_documents(db, storage, embedder)
    assert (await items(api, world, "document"))[0]["status"] == "indexed"


# EXCLUSIONS


async def chunk_count(db, **where) -> int:
    clause = " AND ".join(f"{key} = :{key}" for key in where) or "true"
    return (await db.execute(text(f"SELECT count(*) FROM rag.chunks WHERE {clause}"), where)).scalar_one()


async def test_excluding_a_task_removes_it_and_what_hangs_from_it(api, db, world, embedder):
    await sync(db, embedder)
    assert await chunk_count(db, task_id=world.task_id) >= 2  # task + comment

    response = await api.post(
        "/indexing/exclusions",
        json={"scope": "task", "source_id": str(world.task_id)},
        headers=headers(world),
    )
    assert response.status_code == 204

    assert await chunk_count(db, task_id=world.task_id) == 0
    # The rest is untouched
    assert await chunk_count(db, task_id=world.other_task_id) >= 1

    task = next(i for i in await items(api, world, "task") if i["item_id"] == str(world.task_id))
    assert task["status"] == "excluded" and task["excluded_by"] == "self"
    comment = (await items(api, world, "comment"))[0]
    assert comment["status"] == "excluded" and comment["excluded_by"] == "task"

    # Re-indexing it is refused
    refused = await api.post(
        "/indexing/reindex",
        json={"source_type": "task", "item_id": str(world.task_id)},
        headers=headers(world),
    )
    assert refused.status_code == 409


async def test_excluded_content_is_not_indexed_again(api, db, world, embedder):
    await api.post(
        "/indexing/exclusions",
        json={"scope": "project", "source_id": str(world.project_id)},
        headers=headers(world),
    )
    await db.execute(
        text("UPDATE core.tasks SET title = 'Cambiado' WHERE task_id = :id"), {"id": world.task_id}
    )
    await db.commit()
    await sync(db, embedder)

    assert await chunk_count(db, project_id=world.project_id) == 0
    assert await chunk_count(db, project_id=world.other_project_id) >= 1
    summary = await overview(api, world)
    # The project, its task and its comment
    assert summary["project"]["excluded"] == 1
    assert summary["task"]["excluded"] == 1
    assert summary["comment"]["excluded"] == 1
    assert summary["task"]["indexed"] == 1


async def test_excluding_a_project_covers_its_documents(api, db, world, storage, embedder):
    document_id = await upload_document(api, world, world.project_id)
    await api.post(
        "/indexing/reindex",
        json={"source_type": "document", "item_id": document_id},
        headers=headers(world),
    )
    await api.post(
        "/indexing/exclusions",
        json={"scope": "project", "source_id": str(world.project_id)},
        headers=headers(world),
    )
    # The queued ingestion was cancelled and nothing is indexed
    await run_documents(db, storage, embedder)
    assert await chunk_count(db, document_id=uuid.UUID(document_id)) == 0
    document = (await items(api, world, "document"))[0]
    assert document["status"] == "excluded" and document["excluded_by"] == "project"


async def test_including_it_again_queues_it(api, db, world, embedder):
    await sync(db, embedder)
    await api.post(
        "/indexing/exclusions",
        json={"scope": "project", "source_id": str(world.project_id)},
        headers=headers(world),
    )
    assert await chunk_count(db, project_id=world.project_id) == 0

    response = await api.delete(
        f"/indexing/exclusions/project/{world.project_id}", headers=headers(world)
    )
    assert response.status_code == 200
    # The project, its task and its comment (there is no history)
    assert response.json() == {"queued": 3}

    await sync(db, embedder)
    assert await chunk_count(db, project_id=world.project_id) >= 3
    assert (await overview(api, world))["task"]["excluded"] == 0
    assert (await db.execute(select(IndexExclusion))).first() is None

    again = await api.delete(
        f"/indexing/exclusions/project/{world.project_id}", headers=headers(world)
    )
    assert again.status_code == 404


async def test_a_task_stays_excluded_when_its_project_is_included(api, db, world, embedder):
    for scope, source_id in (("project", world.project_id), ("task", world.task_id)):
        await api.post(
            "/indexing/exclusions",
            json={"scope": scope, "source_id": str(source_id)},
            headers=headers(world),
        )
    await api.delete(f"/indexing/exclusions/project/{world.project_id}", headers=headers(world))
    await sync(db, embedder)

    assert await chunk_count(db, task_id=world.task_id) == 0
    task = next(i for i in await items(api, world, "task") if i["item_id"] == str(world.task_id))
    assert task["excluded_by"] == "self"
    assert (await chunk_count(db, project_id=world.project_id, source_type="project")) == 1


# DOCUMENTS SHOW IT

async def document_flags(api, world) -> dict[str, bool]:
    response = await api.get("/documents", params={"page_size": 100}, headers=headers(world))
    assert response.status_code == 200, response.text
    return {item["title"]: item["excluded"] for item in response.json()["items"]}


async def test_documents_report_their_exclusion(api, world):
    organization_document = await upload_document(api, world)
    project_document = await upload_document(api, world, world.project_id)
    other_document = await upload_document(api, world, world.other_project_id)
    assert set((await document_flags(api, world)).values()) == {False}

    # The document itself, and the project that contains it
    await api.post(
        "/indexing/exclusions",
        json={"scope": "document", "source_id": organization_document},
        headers=headers(world),
    )
    await api.post(
        "/indexing/exclusions",
        json={"scope": "project", "source_id": str(world.project_id)},
        headers=headers(world),
    )

    flags = {}
    for document_id in (organization_document, project_document, other_document):
        response = await api.get(f"/documents/{document_id}", headers=headers(world))
        flags[document_id] = response.json()["excluded"]
    assert flags == {organization_document: True, project_document: True, other_document: False}

    # Members see it too: the documents page shows the badge to everyone
    as_member = await api.get(
        f"/documents/{organization_document}", headers=headers(world, world.member)
    )
    assert as_member.json()["excluded"] is True
