"""Synchronization of the index with core, by polling (domain-api is not changed).

Polling: for each source (projects, work items, comments, history) it reads the
rows changed after its cursor, plus the rows of the last minutes (an overlap window,
measured from now, that catches transactions committed late), and queues a sync job
per source. A row older than the window is read once: it is never read again. Deletions need nothing: the FKs
delete the chunks with their source.

Processing: renders the text of each source, compares the hashes with the indexed
chunks and only embeds what changed (e.g. changing the status of a task costs no
embeddings, except for its history). The texts of a batch of jobs are embedded in
one request.
"""

import datetime
import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import Select, and_, delete, func, or_, select, tuple_
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.external_tables import bug_details, comments, projects, task_events, tasks

from . import exclusions, jobs
from .embeddings import Embedder, EmbeddingError
from .models import Chunk, IngestionJob, SourceType, SyncCursor, SyncedSourceType
from .renderers import RENDERERS, RenderedSource
from .store import SourceColumns, indexed_hashes, replace_chunks

logger = logging.getLogger(__name__)


# POLLING


def _feeds() -> dict[SyncedSourceType, Select]:
    task_ts = func.greatest(
        tasks.c.updated_at, func.coalesce(bug_details.c.updated_at, tasks.c.updated_at)
    )
    return {
        SyncedSourceType.PROJECT: select(
            projects.c.updated_at.label("ts"),
            projects.c.project_id.label("id"),
            projects.c.organization_id,
            projects.c.project_id,
        ),
        SyncedSourceType.TASK: select(
            task_ts.label("ts"),
            tasks.c.task_id.label("id"),
            tasks.c.organization_id,
            tasks.c.project_id,
            tasks.c.task_id,
        ).outerjoin(bug_details, bug_details.c.task_id == tasks.c.task_id),
        SyncedSourceType.COMMENT: select(
            comments.c.updated_at.label("ts"),
            comments.c.comment_id.label("id"),
            comments.c.organization_id,
            comments.c.project_id,
            comments.c.task_id,
            comments.c.comment_id,
        ),
        # Every new event regenerates the history of its work item
        SyncedSourceType.TASK_HISTORY: select(
            task_events.c.created_at.label("ts"),
            task_events.c.event_id.label("id"),
            task_events.c.organization_id,
            task_events.c.project_id,
            task_events.c.task_id,
        ),
    }


def _job_row(source_type: SyncedSourceType, row) -> dict:
    job = {
        "organization_id": row.organization_id,
        "source_type": SourceType(source_type.value),
        "project_id": row.project_id,
    }
    if source_type is not SyncedSourceType.PROJECT:
        job["task_id"] = row.task_id
    if source_type is SyncedSourceType.COMMENT:
        job["comment_id"] = row.comment_id
    return job


async def ensure_cursors(db: AsyncSession) -> None:
    """A source without its cursor would be skipped by every polling pass, and nothing would
    be indexed. The missing cursors start now: only the changes from here on are read (no
    backfill of the existing rows)."""
    now = datetime.datetime.now(datetime.UTC)
    created = (
        (
            await db.execute(
                pg_insert(SyncCursor)
                .values(
                    [
                        {"source_type": source, "last_seen_at": now, "last_seen_id": None}
                        for source in SyncedSourceType
                    ]
                )
                .on_conflict_do_nothing(index_elements=[SyncCursor.source_type])
                .returning(SyncCursor.source_type)
            )
        )
        .scalars()
        .all()
    )
    if created:
        logger.warning("Created the missing sync cursors, starting now: %s", ", ".join(created))
    await db.commit()


async def poll_core(db: AsyncSession) -> int:
    """One polling pass over every source. Returns the number of changed rows read.
    The cursors are locked (SKIP LOCKED): two workers never poll the same source."""
    await ensure_cursors(db)
    overlap = datetime.timedelta(minutes=settings.sync_overlap_minutes)
    feeds = _feeds()
    total = 0
    for source_type, base in feeds.items():
        cursor = (
            await db.execute(
                select(SyncCursor)
                .where(SyncCursor.source_type == source_type)
                .with_for_update(skip_locked=True)
            )
        ).scalar_one_or_none()
        if cursor is None:
            continue
        query = base.subquery()
        last: tuple[datetime.datetime, uuid.UUID] | None = None
        while True:
            page = select(query)
            if cursor.last_seen_at is not None:
                # After the cursor, or recent enough to have been committed late. The window
                # is measured from now (database clock, the one that sets the timestamps),
                # not from the cursor: otherwise the last changed rows would be read again
                # by every pass, forever
                if cursor.last_seen_id is not None:
                    after_cursor = tuple_(query.c.ts, query.c.id) > tuple_(
                        cursor.last_seen_at, cursor.last_seen_id
                    )
                else:
                    after_cursor = query.c.ts >= cursor.last_seen_at
                page = page.where(or_(after_cursor, query.c.ts >= func.now() - overlap))
            if last is not None:
                page = page.where(tuple_(query.c.ts, query.c.id) > tuple_(*last))
            rows = (
                await db.execute(
                    page.order_by(query.c.ts, query.c.id).limit(settings.sync_batch_size)
                )
            ).all()
            if not rows:
                break
            await jobs.enqueue_sync_jobs(db, (_job_row(source_type, row) for row in rows))
            total += len(rows)
            last = (rows[-1].ts, rows[-1].id)
            if len(rows) < settings.sync_batch_size:
                break
        if last is not None and _is_after_cursor(cursor, last):
            cursor.last_seen_at, cursor.last_seen_id = last
        # Commit per source: releases its cursor and makes its jobs visible
        await db.commit()
    return total


def _is_after_cursor(cursor: SyncCursor, last: tuple[datetime.datetime, uuid.UUID]) -> bool:
    """Whether ``last`` (timestamp, id) is beyond the cursor. Rows of the overlap window
    that are behind it do not move it back."""
    if cursor.last_seen_at is None:
        return True
    if cursor.last_seen_id is None:
        return last[0] > cursor.last_seen_at
    return last > (cursor.last_seen_at, cursor.last_seen_id)


# PROCESSING


@dataclass(slots=True)
class _Plan:
    job: IngestionJob
    rendered: RenderedSource | None
    # Kept out of the index: what was indexed is removed
    excluded: bool = False
    # Indexes of the texts of this job in the batch request (None: nothing to embed)
    vectors: slice | None = None


async def process_sync_jobs(
    db: AsyncSession, embedder: Embedder, claimed: Sequence[IngestionJob]
) -> None:
    plans: list[_Plan] = []
    texts: list[str] = []
    titles: list[str] = []
    for job in claimed:
        try:
            if await _job_excluded(db, job):
                plans.append(_Plan(job, None, excluded=True))
                continue
            source_key = jobs.source_id(job)
            rendered = await RENDERERS[SourceType(job.source_type)](db, source_key)
            plan = _Plan(job, rendered)
            if rendered is not None and rendered.chunks:
                hashes = [chunk.content_hash for chunk in rendered.chunks]
                current = await indexed_hashes(db, job.source_type, source_key, embedder.model_id)
                if current != hashes:
                    plan.vectors = slice(len(texts), len(texts) + len(rendered.chunks))
                    texts.extend(chunk.content for chunk in rendered.chunks)
                    titles.extend([rendered.title] * len(rendered.chunks))
                else:
                    # Unchanged: nothing to write
                    await jobs.complete_job(db, job.ingestion_job_id)
                    continue
            plans.append(plan)
        except Exception as exc:
            logger.exception("Could not render sync job %s", job.ingestion_job_id)
            await jobs.fail_job(db, job, f"{type(exc).__name__}: {exc}", retryable=True)
    await db.rollback()  # end the read transaction before the (slow) request

    vectors: list[list[float]] = []
    if texts:
        try:
            vectors = await embedder.embed_documents(texts, titles)
        except EmbeddingError as exc:
            logger.warning("Embedding failed for %d sync jobs: %s", len(plans), exc)
            for plan in plans:
                if plan.vectors is not None:
                    await jobs.fail_job(db, plan.job, str(exc), retryable=True)
            plans = [plan for plan in plans if plan.vectors is None]

    for plan in plans:
        try:
            await _write(db, plan, vectors, embedder.model_id)
        except Exception as exc:
            logger.exception("Could not write sync job %s", plan.job.ingestion_job_id)
            await jobs.fail_job(db, plan.job, f"{type(exc).__name__}: {exc}", retryable=True)


async def _write(
    db: AsyncSession, plan: _Plan, vectors: list[list[float]], embedding_model: str
) -> None:
    job, rendered = plan.job, plan.rendered
    source_type = SourceType(job.source_type)
    source_key = jobs.source_id(job)
    delete_where = and_(Chunk.source_type == source_type, Chunk.source_key == source_key)
    # Excluded while it was being embedded (or after it was planned): write nothing
    if plan.excluded or await _job_excluded(db, job):
        await db.execute(delete(Chunk).where(delete_where))
    elif rendered is None:
        # The source no longer exists (its chunks went with it): nothing to do
        pass
    elif not rendered.chunks or plan.vectors is None:
        # No text left: remove what was indexed
        await replace_chunks(
            db,
            delete_where=delete_where,
            source=_columns(rendered),
            chunks=[],
            vectors=[],
            embedding_model=embedding_model,
        )
    else:
        await replace_chunks(
            db,
            delete_where=delete_where,
            source=_columns(rendered),
            chunks=rendered.chunks,
            vectors=vectors[plan.vectors],
            embedding_model=embedding_model,
        )
    await jobs.complete_job(db, job.ingestion_job_id, commit=False)
    await db.commit()


async def _job_excluded(db: AsyncSession, job: IngestionJob) -> bool:
    return await exclusions.is_excluded(
        db,
        project_id=job.project_id,
        task_id=job.task_id,
        comment_id=job.comment_id,
        document_id=job.document_id,
    )


def _columns(rendered: RenderedSource) -> SourceColumns:
    return SourceColumns(
        organization_id=rendered.organization_id,
        source_type=rendered.source_type,
        project_id=rendered.project_id,
        task_id=rendered.task_id,
        comment_id=rendered.comment_id,
    )


async def reset_cursors(db: AsyncSession) -> None:
    """Backfill: the next polling pass reads every row of core again."""
    await db.execute(SyncCursor.__table__.update().values(last_seen_at=None, last_seen_id=None))
    await db.commit()
