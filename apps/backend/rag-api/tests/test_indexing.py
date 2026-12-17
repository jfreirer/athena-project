"""Ingestion of documents, synchronization with core and the worker (fake
embeddings, local storage)."""

import datetime
import uuid
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, text

from app.core import runtime_settings
from app.core.config import settings
from app.core.storage import LocalStorage, get_storage
from app.main import app
from app.modules.documents.models import Document, DocumentVersion
from app.modules.indexing import jobs
from app.modules.indexing.embeddings import approx_tokens
from app.modules.indexing.ingest import process_document_job
from app.modules.indexing.models import Chunk, ChunkEmbedding, IngestionJob, SyncCursor, SyncedSourceType
from app.modules.indexing.renderers import describe_event
from app.modules.indexing.sync import (
    _is_after_cursor,
    poll_core,
    process_sync_jobs,
    reset_cursors,
)
from app.worker import Worker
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
    project_id: uuid.UUID
    task_id: uuid.UUID


@pytest.fixture
async def world(db) -> World:
    organization_id = await create_organization(db)
    admin = await create_user(db, "ana@acme.test")
    await db.execute(
        text("UPDATE core.users SET full_name = 'Ana' WHERE user_id = :id"), {"id": admin}
    )
    await add_membership(db, admin, organization_id, "admin")
    project_id = await create_project(db, organization_id, "ATH")
    task_id = await create_task(db, organization_id, project_id)
    await db.commit()
    return World(organization_id, admin, project_id, task_id)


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


async def upload(
    api, world, content: bytes, filename: str = "policy.pdf", *, index: bool = True, **fields
) -> dict:
    """Uploads a document. Uploads are not indexed by themselves: ``index`` asks for it, as an
    admin does from the Indexación screen."""
    response = await api.post(
        "/documents",
        data={"scope": "organization", **{key: str(value) for key, value in fields.items()}},
        files={"file": (filename, content, "application/pdf")},
        headers=auth_headers(world.admin, world.organization_id),
    )
    assert response.status_code == 201, response.text
    document = response.json()
    if index:
        queued = await api.post(
            "/indexing/reindex",
            json={"source_type": "document", "item_id": document["document_id"]},
            headers=auth_headers(world.admin, world.organization_id),
        )
        assert queued.json() == {"queued": 1}, queued.text
    return document


async def new_version(api, world, document_id: str, content: bytes) -> dict:
    response = await api.post(
        f"/documents/{document_id}/versions",
        files={"file": ("policy.pdf", content, "application/pdf")},
        headers=auth_headers(world.admin, world.organization_id),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def run_document_jobs(db, storage, embedder) -> int:
    claimed = await jobs.claim_jobs(db, worker=WORKER, limit=10, documents=True)
    for job in claimed:
        await process_document_job(db, storage, embedder, job)
    return len(claimed)


async def sync(db, embedder) -> int:
    """A polling pass and the processing of every queued sync job."""
    await poll_core(db)
    total = 0
    while claimed := await jobs.claim_jobs(db, worker=WORKER, limit=50, documents=False):
        await process_sync_jobs(db, embedder, claimed)
        total += len(claimed)
    return total


async def scalar(db, sql: str, **params):
    return (await db.execute(text(sql), params)).scalar_one()


async def chunks_of(db, source_type: str) -> list[str]:
    result = await db.execute(
        select(Chunk.content)
        .where(Chunk.source_type == source_type)
        .order_by(Chunk.source_key, Chunk.chunk_index)
    )
    return list(result.scalars())


# DOCUMENTS


async def test_ingest_a_document(api, world, db, storage, embedder):
    document = await upload(api, world, pdf_with_pages("Vacation policy", "Twenty three days"))
    assert await run_document_jobs(db, storage, embedder) == 1

    version = (await db.execute(select(DocumentVersion))).scalar_one()
    assert version.status == "indexed"
    assert version.indexed_at is not None
    assert version.processing_config["embedding_model"] == "gemini-embedding-001@768"
    assert version.processing_config["parser"].startswith("pypdf ")
    indexed = await scalar(db, "SELECT indexed_version_id FROM rag.documents")
    assert str(indexed) == document["current_version"]["document_version_id"]

    chunks = (await db.execute(select(Chunk).order_by(Chunk.chunk_index))).scalars().all()
    # Each chunk says which document it is from and where in it
    assert [(chunk.content, chunk.metadata_) for chunk in chunks] == [
        ("Documento «policy» · página 1\n\nVacation policy", {"page": 1}),
        ("Documento «policy» · página 2\n\nTwenty three days", {"page": 2}),
    ]
    embeddings = (await db.execute(select(ChunkEmbedding))).scalars().all()
    assert {embedding.embedding_model for embedding in embeddings} == {embedder.model_id}
    assert all(embedding.organization_id == world.organization_id for embedding in embeddings)
    # The title of the document goes with every text
    assert embedder.titles == [["policy", "policy"]]
    job = (await db.execute(select(IngestionJob))).scalar_one()
    assert (job.status, job.stage, job.locked_by) == ("succeeded", None, None)


async def test_new_version_replaces_the_chunks(api, world, db, storage, embedder):
    document = await upload(api, world, pdf_with_pages("Old text"))
    await run_document_jobs(db, storage, embedder)
    await new_version(api, world, document["document_id"], pdf_with_pages("New text"))
    await run_document_jobs(db, storage, embedder)

    assert await chunks_of(db, "document") == ["Documento «policy» · página 1\n\nNew text"]
    assert await scalar(db, "SELECT count(*) FROM rag.chunk_embeddings") == 1
    statuses = (
        (await db.execute(text("SELECT status FROM rag.document_versions ORDER BY version_number")))
        .scalars()
        .all()
    )
    # The old version keeps its history; its chunks are gone
    assert statuses == ["indexed", "indexed"]


async def test_the_description_is_indexed_apart_from_the_text(api, world, db, storage, embedder):
    await upload(
        api, world, pdf_with_pages("Vacation policy"), description="Días libres y permisos"
    )
    await run_document_jobs(db, storage, embedder)

    chunks = (await db.execute(select(Chunk).order_by(Chunk.chunk_index))).scalars().all()
    assert [(chunk.content, chunk.metadata_) for chunk in chunks] == [
        ("Documento «policy» · descripción\n\nDías libres y permisos", {"part": "description"}),
        ("Documento «policy» · página 1\n\nVacation policy", {"page": 1}),
    ]


async def test_a_document_without_text_is_not_indexed_for_its_description(
    api, world, db, storage, embedder
):
    await upload(api, world, pdf_with_pages(""), description="Escaneado")
    await run_document_jobs(db, storage, embedder)
    assert await scalar(db, "SELECT count(*) FROM rag.chunks") == 0
    assert await scalar(db, "SELECT status FROM rag.document_versions") == "failed"


async def edit_document(api, world, db, document_id: str, **fields):
    response = await api.patch(
        f"/documents/{document_id}",
        json=fields,
        headers=auth_headers(world.admin, world.organization_id),
    )
    assert response.status_code == 200, response.text
    # The session of the test must not hold a transaction older than the job just queued
    await db.rollback()


async def test_editing_the_title_or_the_description_indexes_the_document_again(
    api, world, db, storage, embedder
):
    document = await upload(api, world, pdf_with_pages("Vacation policy"))
    await run_document_jobs(db, storage, embedder)
    embedder.calls.clear()

    await edit_document(api, world, db, document["document_id"], title="Vacaciones")
    assert await run_document_jobs(db, storage, embedder) == 1
    assert await chunks_of(db, "document") == [
        "Documento «Vacaciones» · página 1\n\nVacation policy"
    ]

    await edit_document(api, world, db, document["document_id"], description="Días libres")
    assert await run_document_jobs(db, storage, embedder) == 1
    assert len(await chunks_of(db, "document")) == 2

    # Nothing about the text changed: nothing to do
    await edit_document(api, world, db, document["document_id"], title="Vacaciones")
    assert await run_document_jobs(db, storage, embedder) == 0


async def test_editing_a_document_that_is_not_indexed_does_not_queue_it(
    api, world, db, storage, embedder
):
    document = await upload(api, world, pdf_with_pages("Vacation policy"), index=False)
    await edit_document(api, world, db, document["document_id"], title="Vacaciones")
    assert await run_document_jobs(db, storage, embedder) == 0
    assert await scalar(db, "SELECT status FROM rag.document_versions") == "not_indexed"


async def test_header_and_text_stay_within_the_chunk_size(
    api, world, db, storage, embedder, monkeypatch
):
    monkeypatch.setattr(settings, "chunk_size_tokens", 120)
    monkeypatch.setattr(settings, "chunk_overlap_tokens", 20)
    long_title = "Manual de procedimientos internos de la organización " * 3
    text_of_the_manual = " ".join(f"Frase {n} del manual." for n in range(80))
    await upload(api, world, pdf_with_pages(text_of_the_manual), title=long_title.strip())
    await run_document_jobs(db, storage, embedder)
    chunks = await chunks_of(db, "document")
    assert len(chunks) > 3
    assert all(approx_tokens(chunk) <= 120 for chunk in chunks)
    assert all(chunk.startswith("Documento «Manual de procedimientos") for chunk in chunks)


async def test_outdated_version_is_not_indexed(api, world, db, storage, embedder):
    document = await upload(api, world, pdf_with_pages("First"))
    first_job = (await db.execute(select(IngestionJob))).scalar_one()
    # The job is taken, and a new version arrives before it is processed
    [claimed] = await jobs.claim_jobs(db, worker=WORKER, limit=1, documents=True)
    await new_version(api, world, document["document_id"], pdf_with_pages("Second"))
    await process_document_job(db, storage, embedder, claimed)

    status = await scalar(
        db,
        "SELECT status FROM rag.ingestion_jobs WHERE ingestion_job_id = :id",
        id=first_job.ingestion_job_id,
    )
    assert status == "cancelled"
    assert embedder.calls == []
    await run_document_jobs(db, storage, embedder)
    assert await chunks_of(db, "document") == ["Documento «policy» · página 1\n\nSecond"]


async def test_document_without_text_fails(api, world, db, storage, embedder):
    await upload(api, world, pdf_with_pages(""))
    await run_document_jobs(db, storage, embedder)
    job = (await db.execute(select(IngestionJob))).scalar_one()
    assert job.status == "failed"
    assert "no extractable text" in job.last_error
    assert await scalar(db, "SELECT status FROM rag.document_versions") == "failed"


async def test_embedding_errors_are_retried_with_backoff(api, world, db, storage, embedder):
    await upload(api, world, pdf_with_pages("Text"))
    embedder.fail = True
    before = datetime.datetime.now(datetime.UTC)
    await run_document_jobs(db, storage, embedder)

    job = (await db.execute(select(IngestionJob))).scalar_one()
    assert (job.status, job.attempts) == ("pending", 1)
    assert job.run_after >= before + datetime.timedelta(seconds=settings.job_retry_base_seconds)
    assert "RESOURCE_EXHAUSTED" in job.last_error
    assert await scalar(db, "SELECT status FROM rag.document_versions") == "pending"
    # Not taken again before its time
    assert await run_document_jobs(db, storage, embedder) == 0

    # Last attempt fails for good
    await db.execute(text("UPDATE rag.ingestion_jobs SET run_after = now(), attempts = 2"))
    await db.commit()
    await run_document_jobs(db, storage, embedder)
    assert await scalar(db, "SELECT status FROM rag.ingestion_jobs") == "failed"
    assert await scalar(db, "SELECT status FROM rag.document_versions") == "failed"


async def test_expired_leases_are_recovered(api, world, db, storage, embedder, monkeypatch):
    await upload(api, world, pdf_with_pages("Text"))
    await jobs.claim_jobs(db, worker="dead-worker", limit=1, documents=True)
    assert await jobs.recover_expired_leases(db) == 0

    monkeypatch.setattr(settings, "job_lease_seconds", 0)
    assert await jobs.recover_expired_leases(db) == 1
    assert await scalar(db, "SELECT status FROM rag.ingestion_jobs") == "pending"
    assert await run_document_jobs(db, storage, embedder) == 1
    assert await scalar(db, "SELECT status FROM rag.ingestion_jobs") == "succeeded"


async def test_two_workers_never_take_the_same_job(api, world, db, storage):
    for name in ("a.pdf", "b.pdf", "c.pdf"):
        await upload(api, world, pdf_with_pages(name), filename=name)
    first = await jobs.claim_jobs(db, worker="one", limit=2, documents=True)
    second = await jobs.claim_jobs(db, worker="two", limit=2, documents=True)
    assert len(first) == 2 and len(second) == 1
    assert not {job.ingestion_job_id for job in first} & {job.ingestion_job_id for job in second}


# CORE SYNCHRONIZATION


async def seed_core(db, world: World) -> dict[str, uuid.UUID]:
    await db.execute(
        text(
            "UPDATE core.projects SET name = 'Athena', description = 'Gestor de proyectos'"
            " WHERE project_id = :id"
        ),
        {"id": world.project_id},
    )
    await db.execute(
        text(
            "UPDATE core.tasks SET title = 'Exportar a CSV', description = 'Botón en el backlog'"
            " WHERE task_id = :id"
        ),
        {"id": world.task_id},
    )
    bug_id = await create_task(db, world.organization_id, world.project_id, number=2)
    await db.execute(
        text("UPDATE core.tasks SET type = 'bug', title = 'Login en blanco' WHERE task_id = :id"),
        {"id": bug_id},
    )
    await db.execute(
        text(
            "INSERT INTO core.bug_details (task_id, organization_id, severity, steps_to_reproduce,"
            " environment) VALUES (:id, :organization_id, 'major', '1. Entrar', 'Safari')"
        ),
        {"id": bug_id, "organization_id": world.organization_id},
    )
    comment_id = await insert_returning(
        db,
        "INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body)"
        " VALUES (:organization_id, :project_id, :task_id, :author, 'Usar punto y coma')"
        " RETURNING comment_id",
        organization_id=world.organization_id,
        project_id=world.project_id,
        task_id=world.task_id,
        author=world.admin,
    )
    await db.execute(
        text(
            "INSERT INTO core.task_events (organization_id, project_id, task_id, actor_id, kind,"
            " data) VALUES (:organization_id, :project_id, :task_id, :actor, 'field_changed',"
            " CAST(:data AS jsonb))"
        ),
        {
            "organization_id": world.organization_id,
            "project_id": world.project_id,
            "task_id": world.task_id,
            "actor": world.admin,
            "data": '{"field": "status", "from": {"name": "Por hacer"}, "to": {"name": "En curso"}}',
        },
    )
    await db.commit()
    return {"bug_id": bug_id, "comment_id": comment_id}


async def test_sync_indexes_core(db, world, embedder):
    ids = await seed_core(db, world)
    await sync(db, embedder)

    assert await chunks_of(db, "project") == ["Proyecto ATH · Athena\n\nGestor de proyectos"]
    assert sorted(await chunks_of(db, "task")) == sorted(
        [
            "ATH-1 · tarea · Exportar a CSV\n\nBotón en el backlog",
            "ATH-2 · bug · Login en blanco\n\nPasos para reproducir:\n1. Entrar\n\nEntorno: Safari",
        ]
    )
    assert await chunks_of(db, "comment") == [
        "Comentario de Ana en ATH-1 · Exportar a CSV\n\nUsar punto y coma"
    ]
    [history] = await chunks_of(db, "task_history")
    assert history.startswith("Historial de ATH-1 · Exportar a CSV\n\n")
    assert history.endswith("Ana cambió el estado de «Por hacer» a «En curso»")

    comment_chunk = (
        await db.execute(select(Chunk).where(Chunk.comment_id == ids["comment_id"]))
    ).scalar_one()
    assert (comment_chunk.project_id, comment_chunk.task_id) == (world.project_id, world.task_id)
    bug_chunk = (
        await db.execute(
            select(Chunk).where(Chunk.task_id == ids["bug_id"], Chunk.source_type == "task")
        )
    ).scalar_one()
    assert bug_chunk.metadata_ == {"key": "ATH-2", "number": 2, "task_type": "bug"}
    # One request for the whole batch
    assert len(embedder.calls) == 1
    # Every chunk has its vector, with the same filter columns
    assert await scalar(
        db,
        "SELECT count(*) FROM rag.chunks c JOIN rag.chunk_embeddings e USING (chunk_id)"
        " WHERE e.project_id IS NOT DISTINCT FROM c.project_id"
        " AND e.task_id IS NOT DISTINCT FROM c.task_id"
        " AND e.comment_id IS NOT DISTINCT FROM c.comment_id",
    ) == await scalar(db, "SELECT count(*) FROM rag.chunks")


async def test_unchanged_sources_are_not_embedded_again(db, world, embedder):
    await seed_core(db, world)
    await sync(db, embedder)
    calls = len(embedder.calls)

    # The overlap window reads the same rows again: same text, no embeddings
    processed = await sync(db, embedder)
    assert processed > 0
    assert len(embedder.calls) == calls


async def test_only_changed_text_is_embedded(db, world, embedder):
    await seed_core(db, world)
    await sync(db, embedder)
    embedder.calls.clear()

    # Changing the priority does not change the indexed text
    await db.execute(
        text("UPDATE core.tasks SET priority = 'high', updated_at = now() WHERE task_id = :id"),
        {"id": world.task_id},
    )
    await db.commit()
    await sync(db, embedder)
    assert embedder.calls == []

    await db.execute(
        text(
            "UPDATE core.tasks SET description = 'Exportar con separador', updated_at = now()"
            " WHERE task_id = :id"
        ),
        {"id": world.task_id},
    )
    await db.commit()
    await sync(db, embedder)
    assert embedder.embedded_texts == ["ATH-1 · tarea · Exportar a CSV\n\nExportar con separador"]


async def test_bug_details_changes_are_synced(db, world, embedder):
    ids = await seed_core(db, world)
    await sync(db, embedder)
    embedder.calls.clear()
    await db.execute(
        text(
            "UPDATE core.bug_details SET environment = 'Firefox', updated_at = now()"
            " WHERE task_id = :id"
        ),
        {"id": ids["bug_id"]},
    )
    await db.commit()
    await sync(db, embedder)
    assert [text.endswith("Entorno: Firefox") for text in embedder.embedded_texts] == [True]


async def test_how_a_bug_was_resolved_is_indexed_apart_from_its_symptoms(db, world, embedder):
    ids = await seed_core(db, world)
    await db.execute(
        text(
            "UPDATE core.bug_details SET resolution = 'fixed', root_cause = 'Cookie caducada',"
            " resolution_summary = 'Renovar el token antes de pintar', fixed_in_version = '2.4.1',"
            " updated_at = now() WHERE task_id = :id"
        ),
        {"id": ids["bug_id"]},
    )
    await db.commit()
    await sync(db, embedder)

    chunks = (
        (
            await db.execute(
                select(Chunk)
                .where(Chunk.task_id == ids["bug_id"], Chunk.source_type == "task")
                .order_by(Chunk.chunk_index)
            )
        )
        .scalars()
        .all()
    )
    symptoms, solution = chunks
    assert symptoms.content.startswith("ATH-2 · bug · Login en blanco\n\nPasos para reproducir:")
    assert "Cookie caducada" not in symptoms.content
    assert solution.content == (
        "ATH-2 · bug · Login en blanco · resolución\n\n"
        "Resolución: corregido\n\nCausa raíz:\nCookie caducada\n\n"
        "Solución aplicada:\nRenovar el token antes de pintar\n\nVersión corregida: 2.4.1"
    )
    assert solution.metadata_ == {
        "key": "ATH-2",
        "number": 2,
        "task_type": "bug",
        "part": "resolution",
    }

    # Writing the resolution later syncs too (and the symptoms are not embedded again)
    embedder.calls.clear()
    await db.execute(
        text(
            "UPDATE core.bug_details SET root_cause = 'Token sin renovar', updated_at = now()"
            " WHERE task_id = :id"
        ),
        {"id": ids["bug_id"]},
    )
    await db.commit()
    await sync(db, embedder)
    assert len(embedder.calls) == 1
    assert [text.startswith("ATH-2 · bug") for text in embedder.embedded_texts] == [True, True]


async def test_a_bug_without_a_resolution_has_no_resolution_chunk(db, world, embedder):
    ids = await seed_core(db, world)
    await sync(db, embedder)
    assert (
        await scalar(
            db,
            "SELECT count(*) FROM rag.chunks WHERE task_id = :id AND source_type = 'task'",
            id=ids["bug_id"],
        )
        == 1
    )


async def test_deleted_sources_leave_the_index(db, world, embedder):
    ids = await seed_core(db, world)
    await sync(db, embedder)
    await db.execute(
        text("DELETE FROM core.comments WHERE comment_id = :id"), {"id": ids["comment_id"]}
    )
    await db.commit()
    assert await chunks_of(db, "comment") == []


async def test_cursor_advances_and_backfill_resets_it(db, world, embedder):
    await seed_core(db, world)
    await sync(db, embedder)
    cursor = (
        await db.execute(select(SyncCursor).where(SyncCursor.source_type == "task"))
    ).scalar_one()
    assert cursor.last_seen_at is not None
    await reset_cursors(db)
    await db.refresh(cursor)
    assert cursor.last_seen_at is None


async def age_core_rows(db) -> None:
    """Everything in core changed an hour ago: outside the overlap window of the polling."""
    for table, column in [
        ("projects", "updated_at"),
        ("tasks", "updated_at"),
        ("bug_details", "updated_at"),
        ("comments", "updated_at"),
        ("task_events", "created_at"),
    ]:
        await db.execute(text(f"UPDATE core.{table} SET {column} = now() - interval '1 hour'"))
    await db.commit()


async def test_rows_older_than_the_window_are_read_only_once(db, world, embedder):
    await seed_core(db, world)
    await age_core_rows(db)

    assert await sync(db, embedder) > 0
    queued = await scalar(db, "SELECT count(*) FROM rag.ingestion_jobs WHERE kind = 'sync'")
    # Nothing changed since: the pass reads nothing and queues nothing, however many times
    assert await poll_core(db) == 0
    assert await poll_core(db) == 0
    assert await scalar(db, "SELECT count(*) FROM rag.ingestion_jobs WHERE kind = 'sync'") == queued


async def test_a_change_after_the_cursor_is_still_read(db, world, embedder):
    await seed_core(db, world)
    await age_core_rows(db)
    await sync(db, embedder)
    assert await poll_core(db) == 0

    await db.execute(
        text("UPDATE core.tasks SET title = 'Otro título', updated_at = now() WHERE task_id = :id"),
        {"id": world.task_id},
    )
    await db.commit()
    assert await poll_core(db) >= 1


def test_the_cursor_only_moves_forward():
    moment = datetime.datetime(2026, 12, 1, 12, 0, tzinfo=datetime.UTC)
    cursor = SyncCursor(
        source_type=SyncedSourceType.TASK, last_seen_at=moment, last_seen_id=uuid.UUID(int=5)
    )
    minute = datetime.timedelta(minutes=1)
    # A row of the overlap window (behind the cursor) does not move it back
    assert not _is_after_cursor(cursor, (moment - minute, uuid.UUID(int=9)))
    assert not _is_after_cursor(cursor, (moment, uuid.UUID(int=5)))
    # Same timestamp, greater id; or a later timestamp
    assert _is_after_cursor(cursor, (moment, uuid.UUID(int=6)))
    assert _is_after_cursor(cursor, (moment + minute, uuid.UUID(int=1)))
    # A cursor without id (just created) goes by the timestamp
    cursor.last_seen_id = None
    assert not _is_after_cursor(cursor, (moment, uuid.UUID(int=6)))
    assert _is_after_cursor(cursor, (moment + minute, uuid.UUID(int=1)))


async def test_missing_cursors_start_now_without_backfilling(db, world, embedder):
    # A row changed a day ago: it is history, not a change to index
    await db.execute(
        text("UPDATE core.tasks SET updated_at = now() - interval '1 day' WHERE task_id = :id"),
        {"id": world.task_id},
    )
    await db.execute(text("DELETE FROM rag.sync_cursors"))
    await db.commit()
    try:
        await poll_core(db)
        cursors = (await db.execute(select(SyncCursor))).scalars().all()
        assert len(cursors) == 4
        assert all(cursor.last_seen_at is not None for cursor in cursors)
        assert await scalar(db, "SELECT count(*) FROM rag.ingestion_jobs WHERE task_id = :id", id=world.task_id) == 0
    finally:
        await db.rollback()
        await db.execute(text("DELETE FROM rag.sync_cursors"))
        await db.execute(
            text(
                "INSERT INTO rag.sync_cursors (source_type, last_seen_at, last_seen_id) VALUES"
                " ('project', NULL, NULL), ('task', NULL, NULL), ('comment', NULL, NULL),"
                " ('task_history', NULL, NULL)"
            )
        )
        await db.commit()


async def test_polling_pages_through_many_rows(db, world, embedder, monkeypatch):
    monkeypatch.setattr(settings, "sync_batch_size", 2)
    for number in range(2, 7):
        await create_task(db, world.organization_id, world.project_id, number=number)
    await db.commit()
    await poll_core(db)
    queued = await scalar(db, "SELECT count(*) FROM rag.ingestion_jobs WHERE source_type = 'task'")
    assert queued == 6


async def test_active_jobs_are_not_duplicated(db, world, embedder):
    await poll_core(db)
    await poll_core(db)
    assert await scalar(db, "SELECT count(*) FROM rag.ingestion_jobs") == 2  # project + task


async def test_failed_embeddings_retry_the_sync_jobs(db, world, embedder):
    await seed_core(db, world)
    embedder.fail = True
    await poll_core(db)
    claimed = await jobs.claim_jobs(db, worker=WORKER, limit=50, documents=False)
    await process_sync_jobs(db, embedder, claimed)
    statuses = (
        (await db.execute(text("SELECT DISTINCT status FROM rag.ingestion_jobs"))).scalars().all()
    )
    assert statuses == ["pending"]
    assert await scalar(db, "SELECT count(*) FROM rag.chunks") == 0


def test_history_descriptions():
    assert describe_event("created", {"type": "bug", "title": "Falla"}) == "creó el bug «Falla»"
    assert describe_event("field_changed", {"field": "description"}) == "editó la descripción"
    assert (
        describe_event(
            "field_changed",
            {"field": "assignee", "from": None, "to": {"name": "Luis"}, "reason": "member_left"},
        )
        == "cambió el responsable de «(vacío)» a «Luis» (el responsable dejó el proyecto)"
    )
    assert (
        describe_event("field_changed", {"field": "estimate", "from": 90, "to": 120})
        == "cambió la estimación de «1h 30m» a «2h»"
    )


# WORKER


async def turn_on_automatic_indexing(db) -> None:
    await db.execute(text("INSERT INTO rag.app_settings (auto_indexing) VALUES (true)"))
    await db.commit()
    runtime_settings.reset()


async def test_worker_pass_indexes_documents_and_core(api, world, db, storage, embedder):
    await turn_on_automatic_indexing(db)
    # Queued by the upload itself
    await upload(api, world, pdf_with_pages("Policy"), index=False)
    worker = Worker(storage, embedder)
    while await worker.run_once():
        pass
    assert await chunks_of(db, "document") == ["Documento «policy» · página 1\n\nPolicy"]
    assert len(await chunks_of(db, "task")) == 1
    pending = await scalar(
        db, "SELECT count(*) FROM rag.ingestion_jobs WHERE status IN ('pending', 'processing')"
    )
    assert pending == 0
    assert await scalar(db, "SELECT count(*) FROM rag.documents") == 1
    assert (await db.execute(select(func.count()).select_from(Document))).scalar_one() == 1

