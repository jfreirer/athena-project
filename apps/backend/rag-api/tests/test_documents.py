"""Documents, versions, downloads and folders through the API (local storage)."""

import datetime
import io
import uuid
import zipfile
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.core.config import settings
from app.core.storage import LocalStorage, get_storage
from app.main import app
from app.modules.documents.maintenance import collect_orphans
from app.modules.indexing.models import IngestionJob
from tests.helpers import (
    add_membership,
    add_project_member,
    auth_headers,
    create_organization,
    create_project,
    create_task,
    create_user,
)

PDF = b"%PDF-1.7\n1 0 obj << >> endobj\ntrailer << >>\n%%EOF\n"


def docx_bytes() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("_rels/.rels", "<Relationships/>")
        archive.writestr("word/document.xml", "<document/>")
    return buffer.getvalue()


@dataclass(frozen=True)
class World:
    organization_id: uuid.UUID
    project_id: uuid.UUID  # ATH: viewer, contributor
    other_project_id: uuid.UUID  # OPS: nobody
    task_id: uuid.UUID  # of ATH
    admin: uuid.UUID
    member: uuid.UUID  # no project role
    viewer: uuid.UUID
    contributor: uuid.UUID
    outsider: uuid.UUID  # another organization
    miembro: uuid.UUID  # organization role contributor ("Miembro"), admin of ATH
    manager: uuid.UUID  # organization role member ("Project Manager"), no project role


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db, "Acme")
    other_organization_id = await create_organization(db, "Other")
    project_id = await create_project(db, organization_id, "ATH")
    other_project_id = await create_project(db, organization_id, "OPS")
    task_id = await create_task(db, organization_id, project_id)
    users = {
        name: await create_user(db, f"{name}@acme.test")
        for name in ("admin", "member", "viewer", "contributor", "outsider", "miembro", "manager")
    }
    await add_membership(db, users["admin"], organization_id, "admin")
    for name in ("member", "viewer", "contributor"):
        await add_membership(db, users[name], organization_id, "contributor")
    await add_membership(db, users["outsider"], other_organization_id, "admin")
    await add_project_member(db, project_id, users["viewer"], organization_id, "viewer")
    await add_project_member(db, project_id, users["contributor"], organization_id, "member")
    await add_membership(db, users["miembro"], organization_id, "contributor")
    await add_membership(db, users["manager"], organization_id, "member")
    await add_project_member(db, project_id, users["miembro"], organization_id, "admin")
    await db.commit()
    return World(organization_id, project_id, other_project_id, task_id, **users)


@pytest.fixture
def storage(tmp_path) -> LocalStorage:
    storage = LocalStorage(tmp_path, public_url="http://test", signing_key=b"k" * 32)
    app.dependency_overrides[get_storage] = lambda: storage
    yield storage
    app.dependency_overrides.clear()


@pytest.fixture
async def api(db, storage):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


class As:
    """Requests on behalf of a user of the world's organization."""

    def __init__(self, api: AsyncClient, world: World, user: str):
        self.api = api
        self.headers = auth_headers(getattr(world, user), world.organization_id)

    async def upload(self, content: bytes = PDF, filename: str = "policy.pdf", **fields):
        data = {key: str(value) for key, value in fields.items() if value is not None}
        data.setdefault("scope", "organization")
        return await self.api.post(
            "/documents",
            data=data,
            files={"file": (filename, content, "application/octet-stream")},
            headers=self.headers,
        )

    async def get(self, url: str, **kwargs):
        return await self.api.get(url, headers=self.headers, **kwargs)

    async def post(self, url: str, **kwargs):
        return await self.api.post(url, headers=self.headers, **kwargs)

    async def patch(self, url: str, json):
        return await self.api.patch(url, json=json, headers=self.headers)

    async def delete(self, url: str):
        return await self.api.delete(url, headers=self.headers)


@pytest.fixture
def as_user(api, world):
    return lambda user: As(api, world, user)


async def stored_keys(storage: LocalStorage) -> list[str]:
    return [stored.key async for stored in storage.list_objects("")]


# UPLOAD


async def test_upload_organization_document(as_user, world, storage, db):
    response = await as_user("admin").upload(filename="Política de vacaciones.pdf")
    assert response.status_code == 201, response.text
    document = response.json()
    assert document["scope"] == "organization"
    assert document["title"] == "Política de vacaciones"
    assert document["created_by"]["email"] == "admin@acme.test"
    version = document["current_version"]
    assert version["version_number"] == 1
    # Uploads are not indexed by themselves
    assert version["status"] == "not_indexed"
    assert version["mime_type"] == "application/pdf"
    assert version["original_filename"] == "Política de vacaciones.pdf"
    assert version["size_bytes"] == len(PDF)

    key = (
        f"orgs/{world.organization_id}/documents/{document['document_id']}"
        f"/versions/{version['document_version_id']}"
    )
    assert await stored_keys(storage) == [key]
    assert (await db.execute(select(IngestionJob))).first() is None


@pytest.mark.parametrize(
    ("user", "scope", "expected"),
    [
        ("member", "organization", 403),
        ("contributor", "project", 201),
        ("viewer", "project", 403),
        ("member", "project", 404),
        ("admin", "project", 201),
    ],
)
async def test_upload_permissions(as_user, world, user, scope, expected):
    project_id = world.project_id if scope == "project" else None
    response = await as_user(user).upload(scope=scope, project_id=project_id)
    assert response.status_code == expected, response.text


async def test_task_document_takes_the_project_of_the_task(as_user, world):
    response = await as_user("contributor").upload(scope="task", task_id=world.task_id)
    assert response.status_code == 201, response.text
    assert response.json()["project_id"] == str(world.project_id)


async def test_task_of_another_project_or_unknown(as_user, world):
    user = as_user("admin")
    wrong_project = await user.upload(
        scope="task", task_id=world.task_id, project_id=world.other_project_id
    )
    unknown = await user.upload(scope="task", task_id=uuid.uuid4())
    assert (wrong_project.status_code, unknown.status_code) == (404, 404)


@pytest.mark.parametrize(
    "fields",
    [
        {"scope": "organization", "project_id": "PROJECT"},
        {"scope": "project"},
        {"scope": "task"},
    ],
)
async def test_scope_fields_are_validated(as_user, world, fields):
    fields = {
        key: world.project_id if value == "PROJECT" else value for key, value in fields.items()
    }
    response = await as_user("admin").upload(**fields)
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("content", "filename", "expected"),
    [
        (b"MZ\x90\x00" + b"\x00" * 100, "virus.pdf", 415),  # executable renamed
        (PDF, "policy.docx", 415),  # extension does not match the content
        (b"plain text", "notes.pdf", 415),
        (b"\xff\xfe\x00bad", "notes.txt", 415),  # not UTF-8
        (b"", "empty.txt", 422),
        ("# Título\n\nTexto".encode(), "README.md", 201),
        ("a;b\n1;2\n".encode(), "data.csv", 201),
    ],
)
async def test_file_type_is_detected_from_the_content(as_user, content, filename, expected):
    response = await as_user("admin").upload(content=content, filename=filename)
    assert response.status_code == expected, response.text


async def test_docx_is_accepted(as_user):
    response = await as_user("admin").upload(content=docx_bytes(), filename="Acta.docx")
    assert response.status_code == 201, response.text
    assert response.json()["current_version"]["mime_type"].endswith("wordprocessingml.document")


async def test_path_in_the_file_name_is_dropped(as_user):
    response = await as_user("admin").upload(filename="C:\\Users\\ana\\policy.pdf")
    assert response.json()["current_version"]["original_filename"] == "policy.pdf"


async def test_too_large_file(as_user, monkeypatch, storage):
    monkeypatch.setattr(settings, "storage_max_upload_bytes", 10)
    response = await as_user("admin").upload()
    assert response.status_code == 413
    assert await stored_keys(storage) == []


async def test_too_large_request_is_rejected_before_reading_it(api, world, monkeypatch):
    monkeypatch.setattr(settings, "storage_max_upload_bytes", 10)
    response = await api.post(
        "/documents",
        content=b"x" * (2 * 1024 * 1024),
        headers={
            **auth_headers(world.admin, world.organization_id),
            "Content-Type": "multipart/form-data; boundary=x",
        },
    )
    assert response.status_code == 413


# VERSIONS


async def test_new_version_becomes_current(as_user, world, storage, db):
    user = as_user("admin")
    document = (await user.upload()).json()
    response = await user.post(
        f"/documents/{document['document_id']}/versions",
        files={"file": ("policy-v2.pdf", PDF + b"% v2\n", "application/pdf")},
    )
    assert response.status_code == 201, response.text
    assert response.json()["current_version"]["version_number"] == 2

    versions = (await user.get(f"/documents/{document['document_id']}/versions")).json()
    assert [version["version_number"] for version in versions] == [2, 1]
    assert len(await stored_keys(storage)) == 2
    # Version 1 was never indexed or queued, so version 2 is not either
    assert response.json()["current_version"]["status"] == "not_indexed"
    assert (await db.execute(select(IngestionJob))).first() is None


async def test_new_version_of_a_queued_document_is_queued(as_user, db):
    user = as_user("admin")
    document = (await user.upload()).json()
    await user.post(
        "/indexing/reindex",
        json={"source_type": "document", "item_id": document["document_id"]},
    )
    response = await user.post(
        f"/documents/{document['document_id']}/versions",
        files={"file": ("policy-v2.pdf", PDF + b"% v2\n", "application/pdf")},
    )
    assert response.status_code == 201, response.text
    assert response.json()["current_version"]["status"] == "pending"
    # The pending ingestion of version 1 is cancelled and version 2 is queued
    statuses = (
        (await db.execute(text("SELECT status FROM rag.ingestion_jobs ORDER BY created_at")))
        .scalars()
        .all()
    )
    assert statuses == ["cancelled", "pending"]


async def test_same_file_is_not_a_new_version(as_user):
    user = as_user("admin")
    document = (await user.upload()).json()
    response = await user.post(
        f"/documents/{document['document_id']}/versions",
        files={"file": ("policy.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 409


async def test_viewer_cannot_upload_versions(as_user, world):
    document = (
        await as_user("contributor").upload(scope="project", project_id=world.project_id)
    ).json()
    response = await as_user("viewer").post(
        f"/documents/{document['document_id']}/versions",
        files={"file": ("v2.pdf", PDF + b"%2", "application/pdf")},
    )
    assert response.status_code == 403


# READ, LIST, DOWNLOAD


async def test_visibility_follows_the_project(as_user, world):
    organization_document = (await as_user("admin").upload(filename="org.pdf")).json()
    project_document = (
        await as_user("contributor").upload(
            filename="ath.pdf", scope="project", project_id=world.project_id
        )
    ).json()
    other_document = (
        await as_user("admin").upload(
            filename="ops.pdf", scope="project", project_id=world.other_project_id
        )
    ).json()

    async def titles(user: str) -> list[str]:
        page = (await as_user(user).get("/documents")).json()
        return [item["title"] for item in page["items"]]

    assert await titles("admin") == ["ath", "ops", "org"]
    assert await titles("viewer") == ["ath", "org"]
    assert await titles("member") == ["org"]

    member = as_user("member")
    assert (
        await member.get(f"/documents/{organization_document['document_id']}")
    ).status_code == 200
    assert (await member.get(f"/documents/{project_document['document_id']}")).status_code == 404
    viewer = as_user("viewer")
    assert (await viewer.get(f"/documents/{other_document['document_id']}")).status_code == 404


async def test_the_project_manager_reads_every_document_but_writes_none_without_a_role(
    as_user, world
):
    organization_document = (await as_user("admin").upload(filename="org.pdf")).json()
    other_document = (
        await as_user("admin").upload(
            filename="ops.pdf", scope="project", project_id=world.other_project_id
        )
    ).json()
    manager = as_user("manager")
    page = (await manager.get("/documents")).json()
    assert sorted(item["title"] for item in page["items"]) == ["ops", "org"]
    for document in (organization_document, other_document):
        assert (await manager.get(f"/documents/{document['document_id']}")).status_code == 200
    # it reads every project, but it writes only where it has a role
    upload = await manager.upload(
        filename="nuevo.pdf", scope="project", project_id=world.other_project_id
    )
    assert upload.status_code == 403
    assert (
        await manager.delete(f"/documents/{other_document['document_id']}")
    ).status_code == 403


async def test_the_miembro_reads_the_organization_documents_and_those_of_its_projects(as_user, world):
    organization_document = (await as_user("admin").upload(filename="org.pdf")).json()
    project_document = (
        await as_user("contributor").upload(
            filename="ath.pdf", scope="project", project_id=world.project_id
        )
    ).json()
    miembro = as_user("miembro")
    page = (await miembro.get("/documents")).json()
    # the organization's documentation and its project's, but not other projects' (OPS)
    assert sorted(item["title"] for item in page["items"]) == ["ath", "org"]
    assert (await miembro.get(f"/documents/{organization_document['document_id']}")).status_code == 200
    assert (await miembro.get(f"/documents/{project_document['document_id']}")).status_code == 200
    # it works on the documents of its project, but writes none of the organization's
    assert (await miembro.upload(filename="mine.pdf", scope="project", project_id=world.project_id)).status_code == 201
    assert (await miembro.upload(filename="org2.pdf")).status_code == 403


async def test_list_filters_and_search(as_user, world):
    user = as_user("admin")
    await user.upload(filename="Vacaciones.pdf")
    await user.upload(filename="Gastos.pdf")
    await user.upload(filename="Specs.pdf", scope="project", project_id=world.project_id)

    async def titles(**params) -> list[str]:
        page = (await user.get("/documents", params=params)).json()
        return [item["title"] for item in page["items"]]

    assert await titles(search="vaca") == ["Vacaciones"]
    assert await titles(scope="organization") == ["Gastos", "Vacaciones"]
    assert await titles(project_id=str(world.project_id)) == ["Specs"]
    assert await titles(sort="title", order="desc") == ["Vacaciones", "Specs", "Gastos"]


async def test_documents_of_another_organization_are_invisible(api, as_user, world):
    document = (await as_user("admin").upload()).json()
    # The outsider is admin of its own organization
    other = await api.get(
        f"/documents/{document['document_id']}",
        headers=auth_headers(world.outsider, world.organization_id),
    )
    assert other.status_code == 403


async def test_download_link(as_user, storage):
    user = as_user("admin")
    document = (await user.upload(filename="Acta ñ.pdf")).json()
    response = await user.get(f"/documents/{document['document_id']}/download")
    assert response.status_code == 307
    assert response.headers["location"].startswith("http://test/storage/local/orgs/")

    link = (
        await user.get(f"/documents/{document['document_id']}/download", params={"redirect": False})
    ).json()
    assert link["expires_in"] == settings.storage_presign_ttl_seconds
    assert "filename=Acta+%C3%B1.pdf" in link["url"]


async def test_download_of_a_version(as_user):
    user = as_user("admin")
    document = (await user.upload()).json()
    version_id = document["current_version"]["document_version_id"]
    ok = await user.get(f"/documents/{document['document_id']}/versions/{version_id}/download")
    missing = await user.get(
        f"/documents/{document['document_id']}/versions/{uuid.uuid4()}/download"
    )
    assert (ok.status_code, missing.status_code) == (307, 404)


# UPDATE AND DELETE


async def test_update_document(as_user):
    user = as_user("admin")
    document = (await user.upload(description="Old")).json()
    response = await user.patch(
        f"/documents/{document['document_id']}", {"title": "Nueva política", "description": None}
    )
    assert response.status_code == 200
    assert (response.json()["title"], response.json()["description"]) == ("Nueva política", None)
    assert (
        await user.patch(f"/documents/{document['document_id']}", {"title": None})
    ).status_code == 422


async def test_delete_document_removes_its_files(as_user, storage, db):
    user = as_user("admin")
    document = (await user.upload()).json()
    await user.post(
        f"/documents/{document['document_id']}/versions",
        files={"file": ("v2.pdf", PDF + b"%2", "application/pdf")},
    )
    response = await user.delete(f"/documents/{document['document_id']}")
    assert response.status_code == 204
    assert await stored_keys(storage) == []
    for table in ("rag.documents", "rag.document_versions", "rag.ingestion_jobs"):
        assert (await db.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0
    assert (await user.get(f"/documents/{document['document_id']}")).status_code == 404


async def test_member_cannot_delete_organization_documents(as_user):
    document = (await as_user("admin").upload()).json()
    response = await as_user("member").delete(f"/documents/{document['document_id']}")
    assert response.status_code == 403


# FOLDERS


async def create_folder(user: As, name: str, **fields):
    return await user.post("/folders", json={"name": name, **fields})


async def test_folders_tree(as_user, world):
    user = as_user("admin")
    parent = (await create_folder(user, "Políticas")).json()
    child = (await create_folder(user, "RRHH", parent_id=parent["folder_id"])).json()
    duplicate = await create_folder(user, "políticas")
    assert duplicate.status_code == 409

    folders = (await user.get("/folders")).json()
    assert [(folder["name"], folder["parent_id"]) for folder in folders] == [
        ("Políticas", None),
        ("RRHH", parent["folder_id"]),
    ]
    # Moving a folder into its own subfolder
    cycle = await user.patch(f"/folders/{parent['folder_id']}", {"parent_id": child["folder_id"]})
    assert cycle.status_code == 409
    moved = await user.patch(
        f"/folders/{child['folder_id']}", {"parent_id": None, "name": "Personas"}
    )
    assert (moved.json()["parent_id"], moved.json()["name"]) == (None, "Personas")


async def test_folder_permissions(as_user, world):
    assert (await create_folder(as_user("member"), "Org")).status_code == 403
    assert (
        await create_folder(as_user("contributor"), "Specs", project_id=str(world.project_id))
    ).status_code == 201
    assert (
        await create_folder(as_user("viewer"), "Specs 2", project_id=str(world.project_id))
    ).status_code == 403
    listing = await as_user("member").get("/folders", params={"project_id": str(world.project_id)})
    assert listing.status_code == 404


async def test_documents_go_in_folders_of_their_project(as_user, world):
    user = as_user("admin")
    organization_folder = (await create_folder(user, "Org")).json()["folder_id"]
    project_folder = (await create_folder(user, "Specs", project_id=str(world.project_id))).json()[
        "folder_id"
    ]

    wrong = await user.upload(
        scope="project", project_id=world.project_id, folder_id=organization_folder
    )
    assert wrong.status_code == 422
    document = (
        await user.upload(scope="project", project_id=world.project_id, folder_id=project_folder)
    ).json()
    assert document["folder_id"] == project_folder

    listing = await user.get("/documents", params={"folder_id": project_folder})
    assert listing.json()["total"] == 1
    # A folder with documents cannot be deleted
    assert (await user.delete(f"/folders/{project_folder}")).status_code == 409
    await user.patch(f"/documents/{document['document_id']}", {"folder_id": None})
    assert (await user.delete(f"/folders/{project_folder}")).status_code == 204


# ORPHAN COLLECTOR


async def test_orphan_collector(as_user, storage, db):
    document = (await as_user("admin").upload()).json()
    for key in ("orgs/x/documents/y/versions/old", "orgs/x/documents/y/versions/new"):
        await storage.put(key, io.BytesIO(b"orphan"), content_type="application/pdf")

    now = datetime.datetime.now(datetime.UTC)
    # Only the objects older than the grace period: here, all of them
    deleted = await collect_orphans(
        db, storage, grace=datetime.timedelta(hours=1), now=now + datetime.timedelta(hours=2)
    )
    assert sorted(deleted) == [
        "orgs/x/documents/y/versions/new",
        "orgs/x/documents/y/versions/old",
    ]
    remaining = await stored_keys(storage)
    assert len(remaining) == 1 and document["document_id"] in remaining[0]


async def test_orphan_collector_respects_the_grace_period(storage, db):
    await storage.put("orgs/x/recent", io.BytesIO(b"uploading"), content_type="text/plain")
    deleted = await collect_orphans(db, storage, grace=datetime.timedelta(hours=1))
    assert deleted == []
