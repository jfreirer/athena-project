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


async def test_every_level_is_listed_together_with_its_codes(as_user, world):
    admin = as_user("admin")
    await admin.upload(filename="Org.pdf")
    await admin.upload(filename="Proyecto.pdf", content=PDF + b"1", scope="project", project_id=world.project_id)
    task_document = await admin.upload(
        filename="Tarea.pdf", content=PDF + b"2", scope="task", task_id=world.task_id
    )
    assert task_document.status_code == 201, task_document.text

    async def listed(user: str, **params) -> dict[str, tuple]:
        page = (await as_user(user).get("/documents", params=params)).json()
        return {i["title"]: (i["scope"], i["project_key"], i["task_identifier"]) for i in page["items"]}

    # No scope filter: the three levels, each with the codes of where it lives
    assert await listed("admin") == {
        "Org": ("organization", None, None),
        "Proyecto": ("project", "ATH", None),
        "Tarea": ("task", "ATH", "ATH-1"),
    }
    # Each role sees what its roles in the projects allow
    assert set(await listed("viewer")) == {"Org", "Proyecto", "Tarea"}
    assert set(await listed("miembro")) == {"Org", "Proyecto", "Tarea"}
    # The Project Manager sees every project; a "Miembro" without a role in ATH only the organization
    assert set(await listed("manager")) == {"Org", "Proyecto", "Tarea"}
    assert set(await listed("member")) == {"Org"}
    # The single read carries the codes too
    document_id = task_document.json()["document_id"]
    one = (await admin.get(f"/documents/{document_id}")).json()
    assert (one["project_key"], one["task_identifier"]) == ("ATH", "ATH-1")


async def test_projects_view_lists_project_and_task_documents(as_user, world):
    admin = as_user("admin")
    await admin.upload(filename="Org.pdf")
    await admin.upload(filename="Proyecto.pdf", content=PDF + b"1", scope="project", project_id=world.project_id)
    await admin.upload(filename="Tarea.pdf", content=PDF + b"2", scope="task", task_id=world.task_id)
    other = await admin.upload(
        filename="Otro.pdf", content=PDF + b"3", scope="project", project_id=world.other_project_id
    )
    assert other.status_code == 201

    async def titles(user="admin", **params) -> list[str]:
        page = (await as_user(user).get("/documents", params=params)).json()
        return sorted(i["title"] for i in page["items"])

    # Several scopes at once: what "Proyectos" shows (project and task documents)
    assert await titles(scope=["project", "task"]) == ["Otro", "Proyecto", "Tarea"]
    assert await titles(scope="task") == ["Tarea"]
    # A project without folder: its own documents and those of its tasks (they have no folder)
    assert await titles(project_id=str(world.project_id), root_only="true") == ["Proyecto", "Tarea"]
    # What the viewer of ATH sees under "Proyectos": ATH only
    assert await titles("viewer", scope=["project", "task"]) == ["Proyecto", "Tarea"]
    # The figures take the same scopes
    stats = (await as_user("admin").get("/documents/stats", params={"scope": ["project", "task"]})).json()
    assert stats["documents"] == 3


@pytest.mark.parametrize(
    ("user", "expected"),
    [
        ("admin", 201),  # organization admin: every project
        ("miembro", 201),  # "Miembro" who is admin of ATH: capped to member, still writes
        ("contributor", 201),  # member of ATH
        ("viewer", 403),  # viewer of ATH: sees it, does not write
        ("manager", 403),  # Project Manager without a role in ATH: sees it, does not write
        ("member", 404),  # "Miembro" without a role in ATH: does not even see it
    ],
)
async def test_who_can_upload_and_create_folders_in_a_project(as_user, world, user, expected):
    upload = await as_user(user).upload(scope="project", project_id=world.project_id)
    folder = await as_user(user).post(
        "/folders", json={"name": "Nueva", "project_id": str(world.project_id), "parent_id": None}
    )
    assert upload.status_code == expected, upload.text
    # Creating folders follows the same rule as uploading
    assert folder.status_code == expected, folder.text


async def test_search_looks_at_title_description_file_and_codes(as_user, world):
    admin = as_user("admin")
    await admin.upload(filename="manual-interno.pdf", scope="organization", title="Guía", description="Para nuevos")
    await admin.upload(filename="Specs.pdf", content=PDF + b"1", scope="project", project_id=world.project_id, title="Alcance")
    await admin.upload(filename="Acta.pdf", content=PDF + b"2", scope="task", task_id=world.task_id, title="Reunión")

    async def titles(search: str, **params) -> list[str]:
        page = (await admin.get("/documents", params={"search": search, **params})).json()
        return sorted(i["title"] for i in page["items"])

    assert await titles("nuevos") == ["Guía"]  # description
    assert await titles("manual-interno") == ["Guía"]  # file name
    assert await titles("ATH") == ["Alcance", "Reunión"]  # project code: its documents and its tasks'
    assert await titles("ath-1") == ["Reunión"]  # task code
    assert await titles("ATH-1") == ["Reunión"]
    assert await titles("zzz") == []
    # The scope filter narrows a search, and the wildcards of the term stay literal
    assert await titles("ATH", scope="task") == ["Reunión"]
    assert await titles("ATH", scope=["project", "task"]) == ["Alcance", "Reunión"]
    assert await titles("ATH", scope="organization") == []
    assert await titles("%") == []


async def test_a_folder_lists_what_it_contains_with_its_subfolders(as_user, world):
    admin = as_user("admin")

    async def folder(name, parent=None, project=None):
        response = await admin.post(
            "/folders", json={"name": name, "project_id": project, "parent_id": parent}
        )
        assert response.status_code == 201, response.text
        return response.json()["folder_id"]

    top = await folder("Políticas")
    child = await folder("RRHH", top)
    grandchild = await folder("Becas", child)
    other = await folder("Otra")
    await admin.upload(filename="Raiz.pdf")
    await admin.upload(filename="Alta.pdf", content=PDF + b"1", folder_id=top)
    await admin.upload(filename="Medio.pdf", content=PDF + b"2", folder_id=child)
    await admin.upload(filename="Fondo.pdf", content=PDF + b"3", folder_id=grandchild)
    await admin.upload(filename="Ajeno.pdf", content=PDF + b"4", folder_id=other)

    async def titles(**params) -> list[str]:
        page = (await admin.get("/documents", params=params)).json()
        return sorted(i["title"] for i in page["items"])

    # Without ``subfolders`` only what is directly in the folder (as before)
    assert await titles(folder_id=top) == ["Alta"]
    # With it, the folder and everything below it, and nothing of its siblings
    assert await titles(folder_id=top, subfolders="true") == ["Alta", "Fondo", "Medio"]
    assert await titles(folder_id=child, subfolders="true") == ["Fondo", "Medio"]
    assert await titles(folder_id=grandchild, subfolders="true") == ["Fondo"]
    # No folder at all: everything of the scope, whatever the folder
    assert len(await titles(scope="organization")) == 5
    assert await titles(scope="organization", root_only="true") == ["Raiz"]
    # A search stays inside the folder
    assert await titles(folder_id=top, subfolders="true", search="Fondo") == ["Fondo"]
    assert await titles(folder_id=top, subfolders="true", search="Ajeno") == []

    # The figures follow the same filter, and count the folders below the selected one
    stats = (await admin.get("/documents/stats", params={"folder_id": top, "subfolders": "true"})).json()
    assert (stats["documents"], stats["folders"]) == (3, 2)
    direct = (await admin.get("/documents/stats", params={"folder_id": top})).json()
    assert direct["documents"] == 1


async def test_counts_by_node_follow_what_the_user_sees(as_user, world):
    admin = as_user("admin")
    folder = (
        await admin.post(
            "/folders", json={"name": "Specs", "project_id": str(world.project_id), "parent_id": None}
        )
    ).json()["folder_id"]
    await admin.upload(filename="Org.pdf")
    await admin.upload(filename="P1.pdf", content=PDF + b"1", scope="project", project_id=world.project_id)
    await admin.upload(
        filename="P2.pdf", content=PDF + b"2", scope="project", project_id=world.project_id, folder_id=folder
    )
    await admin.upload(filename="T.pdf", content=PDF + b"3", scope="task", task_id=world.task_id)
    await admin.upload(
        filename="Otro.pdf", content=PDF + b"4", scope="project", project_id=world.other_project_id
    )

    counts = (await admin.get("/documents/counts")).json()
    assert counts["total"] == 5
    assert counts["organization"] == 1
    # By project: its own documents and those of its tasks
    assert counts["projects"] == {str(world.project_id): 3, str(world.other_project_id): 1}
    assert counts["folders"] == {folder: 1}

    # The viewer of ATH does not count what it cannot see
    viewer = (await as_user("viewer").get("/documents/counts")).json()
    assert viewer["total"] == 4
    assert str(world.other_project_id) not in viewer["projects"]
    # The "Miembro" without a role in ATH only sees the organization's
    plain = (await as_user("member").get("/documents/counts")).json()
    assert (plain["total"], plain["projects"], plain["folders"]) == (1, {}, {})


async def test_the_list_is_paginated_in_a_stable_order(as_user, world):
    admin = as_user("admin")
    for index in range(5):
        await admin.upload(filename=f"Doc {index}.pdf", content=PDF + str(index).encode())

    first = (await admin.get("/documents", params={"page_size": 2, "page": 1})).json()
    second = (await admin.get("/documents", params={"page_size": 2, "page": 2})).json()
    third = (await admin.get("/documents", params={"page_size": 2, "page": 3})).json()
    assert (first["total"], first["pages"]) == (5, 3)
    titles = [i["title"] for page in (first, second, third) for i in page["items"]]
    assert titles == [f"Doc {index}" for index in range(5)]


async def test_stats_count_what_the_user_can_see(as_user, world, db):
    admin = as_user("admin")
    indexed = (await admin.upload(filename="Indexado.pdf")).json()
    failed = (await admin.upload(filename="Roto.pdf", content=PDF + b"1")).json()
    pending = (await admin.upload(filename="Cola.pdf", content=PDF + b"2")).json()
    excluded = (await admin.upload(filename="Excluido.pdf", content=PDF + b"3")).json()
    await admin.upload(filename="Sin indexar.pdf", content=PDF + b"4")
    await admin.upload(filename="Specs.pdf", content=PDF + b"5", scope="project", project_id=world.project_id)
    await admin.upload(filename="Ops.pdf", content=PDF + b"6", scope="project", project_id=world.other_project_id)
    await admin.post("/folders", json={"name": "Políticas", "project_id": None, "parent_id": None})
    await admin.post("/folders", json={"name": "ATH", "project_id": str(world.project_id), "parent_id": None})

    for document, status in ((indexed, "indexed"), (failed, "failed"), (pending, "processing")):
        await db.execute(
            text("UPDATE rag.document_versions SET status = :status WHERE document_version_id = :id"),
            {"status": status, "id": document["current_version"]["document_version_id"]},
        )
    await db.execute(
        text(
            "INSERT INTO rag.index_exclusions (organization_id, scope, source_id)"
            " VALUES (:organization_id, 'document', :id)"
        ),
        {"organization_id": world.organization_id, "id": excluded["document_id"]},
    )
    # An old document is not "recent"
    await db.execute(
        text("UPDATE rag.documents SET created_at = now() - interval '90 days' WHERE title = 'Indexado'")
    )
    await db.commit()

    organization = (await admin.get("/documents/stats", params={"scope": "organization"})).json()
    assert organization == {
        "documents": 5,
        "folders": 1,  # only the folder of the organization
        "size_bytes": len(PDF) * 5 + 4,
        "versions": 5,
        "indexed": 1,
        "not_indexed": 2,
        "in_progress": 1,
        "failed": 1,
        "excluded": 1,
        "recent": 4,
        "recent_days": 30,
        "last_updated_at": organization["last_updated_at"],
    }
    assert organization["last_updated_at"] is not None

    # Everything the admin sees, and the documents of one project
    assert (await admin.get("/documents/stats")).json()["documents"] == 7
    project = (await admin.get("/documents/stats", params={"project_id": str(world.project_id)})).json()
    assert (project["documents"], project["folders"]) == (1, 1)

    # The viewer of ATH only sees the organization and ATH documents
    assert (await as_user("viewer").get("/documents/stats")).json()["documents"] == 6
    # The "Miembro" without project role only sees the organization ones
    assert (await as_user("miembro").get("/documents/stats", params={"project_id": str(world.other_project_id)})).json()["documents"] == 0


async def test_stats_of_nothing(as_user):
    stats = (await as_user("admin").get("/documents/stats")).json()
    assert (stats["documents"], stats["size_bytes"], stats["versions"], stats["last_updated_at"]) == (
        0,
        0,
        0,
        None,
    )


async def test_stats_of_another_organization_are_not_counted(api, as_user, world):
    await as_user("admin").upload()
    other = await api.get(
        "/documents/stats", headers=auth_headers(world.outsider, world.organization_id)
    )
    assert other.status_code == 403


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
