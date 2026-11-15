"""Processing queue in Postgres (rag.ingestion_jobs).

Workers take jobs with ``SELECT ... FOR UPDATE SKIP LOCKED``, so several workers
never take the same job. A taken job has a lease: if its worker dies, the job is
taken again when the lease expires. Failed jobs are retried with exponential
backoff until ``max_attempts``.

All the functions commit (a job's state must be visible to other workers at once).
Updates go by id with core statements: a job may have been deleted meanwhile by a
cascade (its source deleted), which is not an error.
"""

import datetime
import os
import socket
import uuid
from collections.abc import Iterable

from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.documents.models import DocumentVersion, DocumentVersionStatus

from .models import (
    IngestionJob,
    IngestionJobKind,
    IngestionJobStage,
    IngestionJobStatus,
    SourceType,
)

MAX_ERROR_LENGTH = 4000


def worker_id() -> str:
    return f"{socket.gethostname()}:{os.getpid()}"[:100]


async def claim_jobs(
    db: AsyncSession,
    *,
    worker: str,
    limit: int,
    documents: bool,
) -> list[IngestionJob]:
    """Takes up to ``limit`` pending jobs whose time has come: document jobs
    (``documents=True``) or core sync jobs. Marks them as processing (one more
    attempt) and commits."""
    source_filter = "source_type = 'document'" if documents else "source_type <> 'document'"
    result = await db.execute(
        text(
            "UPDATE rag.ingestion_jobs SET status = 'processing', attempts = attempts + 1,"
            " locked_at = now(), locked_by = :worker, started_at = now(), updated_at = now()"
            " WHERE ingestion_job_id IN ("
            "  SELECT ingestion_job_id FROM rag.ingestion_jobs"
            "  WHERE status = 'pending' AND run_after <= now() AND attempts < max_attempts"
            f"  AND {source_filter}"
            "  ORDER BY run_after, ingestion_job_id LIMIT :limit"
            "  FOR UPDATE SKIP LOCKED"
            ") RETURNING ingestion_job_id"
        ),
        {"worker": worker, "limit": limit},
    )
    ids = list(result.scalars())
    await db.commit()
    if not ids:
        return []
    jobs = await db.execute(
        select(IngestionJob)
        .where(IngestionJob.ingestion_job_id.in_(ids))
        .order_by(IngestionJob.run_after, IngestionJob.ingestion_job_id)
        .execution_options(populate_existing=True)
    )
    claimed = list(jobs.scalars())
    # Detached: a later rollback must not expire them (their state is only updated
    # with statements by id)
    for job in claimed:
        db.expunge(job)
    await db.rollback()
    return claimed


async def set_stage(db: AsyncSession, job: IngestionJob, stage: IngestionJobStage) -> None:
    await db.execute(
        update(IngestionJob)
        .where(IngestionJob.ingestion_job_id == job.ingestion_job_id)
        .values(stage=stage, updated_at=func.now())
    )
    await db.commit()


def _finished(status: IngestionJobStatus) -> dict:
    return {
        "status": status,
        "stage": None,
        "locked_at": None,
        "locked_by": None,
        "finished_at": func.now(),
        "updated_at": func.now(),
    }


async def complete_job(db: AsyncSession, job_id: uuid.UUID, *, commit: bool = True) -> None:
    await db.execute(
        update(IngestionJob)
        .where(IngestionJob.ingestion_job_id == job_id)
        .values(**_finished(IngestionJobStatus.SUCCEEDED), last_error=None)
    )
    if commit:
        await db.commit()


async def cancel_job(db: AsyncSession, job_id: uuid.UUID, reason: str) -> None:
    await db.execute(
        update(IngestionJob)
        .where(IngestionJob.ingestion_job_id == job_id)
        .values(**_finished(IngestionJobStatus.CANCELLED), last_error=reason)
    )
    await db.commit()


def retry_delay(attempt: int) -> datetime.timedelta:
    return datetime.timedelta(seconds=settings.job_retry_base_seconds * 2 ** max(0, attempt - 1))


async def fail_job(db: AsyncSession, job: IngestionJob, error: str, *, retryable: bool) -> bool:
    """Retries the job later, or marks it (and its document version) as failed.
    Returns True if it will be retried. Rolls back any pending work first."""
    await db.rollback()
    error = error[:MAX_ERROR_LENGTH]
    if retryable and job.attempts < job.max_attempts:
        await db.execute(
            update(IngestionJob)
            .where(IngestionJob.ingestion_job_id == job.ingestion_job_id)
            .values(
                status=IngestionJobStatus.PENDING,
                stage=None,
                locked_at=None,
                locked_by=None,
                run_after=func.now() + retry_delay(job.attempts),
                last_error=error,
                updated_at=func.now(),
            )
        )
        if job.document_version_id is not None:
            await db.execute(
                update(DocumentVersion)
                .where(
                    DocumentVersion.document_version_id == job.document_version_id,
                    DocumentVersion.status == DocumentVersionStatus.PROCESSING,
                )
                .values(status=DocumentVersionStatus.PENDING)
            )
        await db.commit()
        return True

    await db.execute(
        update(IngestionJob)
        .where(IngestionJob.ingestion_job_id == job.ingestion_job_id)
        .values(**_finished(IngestionJobStatus.FAILED), last_error=error)
    )
    if job.document_version_id is not None:
        await db.execute(
            update(DocumentVersion)
            .where(
                DocumentVersion.document_version_id == job.document_version_id,
                DocumentVersion.status != DocumentVersionStatus.INDEXED,
            )
            .values(status=DocumentVersionStatus.FAILED)
        )
    await db.commit()
    return False


async def recover_expired_leases(db: AsyncSession) -> int:
    """Jobs whose worker died: back to pending (or failed if out of attempts)."""
    result = await db.execute(
        text(
            "UPDATE rag.ingestion_jobs SET"
            " status = CASE WHEN attempts >= max_attempts THEN 'failed' ELSE 'pending' END,"
            " finished_at = CASE WHEN attempts >= max_attempts THEN now() END,"
            " stage = NULL, locked_at = NULL, locked_by = NULL, run_after = now(),"
            " last_error = 'The worker did not finish the job in time', updated_at = now()"
            " WHERE status = 'processing'"
            " AND locked_at < now() - make_interval(secs => :lease)"
            " RETURNING status, document_version_id"
        ),
        {"lease": settings.job_lease_seconds},
    )
    rows = result.all()
    failed_versions = [
        row.document_version_id
        for row in rows
        if row.status == "failed" and row.document_version_id is not None
    ]
    if failed_versions:
        await db.execute(
            update(DocumentVersion)
            .where(
                DocumentVersion.document_version_id.in_(failed_versions),
                DocumentVersion.status != DocumentVersionStatus.INDEXED,
            )
            .values(status=DocumentVersionStatus.FAILED)
        )
    await db.commit()
    return len(rows)


async def enqueue_sync_jobs(db: AsyncSession, rows: Iterable[dict]) -> None:
    """Queues sync jobs of core sources. Sources that already have an active job are
    skipped (the active job will read their latest data, or the next polling pass,
    which re-reads a window of recent changes, will queue them again). Does not
    commit."""
    unique = {
        (row["source_type"], row.get("project_id"), row.get("task_id"), row.get("comment_id")): row
        for row in rows
    }
    if not unique:
        return
    values = [
        {
            "organization_id": row["organization_id"],
            "source_type": row["source_type"],
            "kind": IngestionJobKind.SYNC,
            "project_id": row.get("project_id"),
            "task_id": row.get("task_id"),
            "comment_id": row.get("comment_id"),
        }
        for row in unique.values()
    ]
    statement = insert(IngestionJob).on_conflict_do_nothing(
        index_elements=["source_type", "source_key", "kind"],
        index_where=text("status IN ('pending', 'processing')"),
    )
    await db.execute(statement, values)


def source_id(job: IngestionJob) -> uuid.UUID:
    """Id of the source of a sync job (the source_key)."""
    match job.source_type:
        case SourceType.PROJECT:
            value = job.project_id
        case SourceType.TASK | SourceType.TASK_HISTORY:
            value = job.task_id
        case SourceType.COMMENT:
            value = job.comment_id
        case _:
            value = job.document_version_id
    assert value is not None
    return value
