"""Work queues stored in Postgres tables (bug resolution suggestions, project plan
drafts): the row is the job.

Same rules as rag.ingestion_jobs: workers take rows with ``SELECT ... FOR UPDATE
SKIP LOCKED``, a taken row has a lease (if its worker dies it is taken again), and
failures are retried with exponential backoff until ``max_attempts``.

The table needs: status (pending / <working> / ...), stage, attempts, max_attempts,
run_after, locked_at, locked_by, started_at, finished_at, last_error, updated_at.
All the methods commit. Updates of a taken row only apply while it is still being
worked on: if the user discards it meanwhile, the worker's result is dropped.
"""

import uuid
from typing import Any

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.indexing.jobs import MAX_ERROR_LENGTH, retry_delay


class TableQueue[M]:
    def __init__(self, model: type[M], *, working: str = "generating", failed: str = "failed"):
        self.model = model
        self.table = model.__table__  # type: ignore[attr-defined]
        [self.id_column] = self.table.primary_key.columns
        self.working = working
        self.failed = failed

    @property
    def _name(self) -> str:
        return f"{self.table.schema}.{self.table.name}"

    async def claim(self, db: AsyncSession, *, worker: str, limit: int) -> list[M]:
        id_name = self.id_column.name
        result = await db.execute(
            text(
                f"UPDATE {self._name} SET status = :working, attempts = attempts + 1,"
                " locked_at = now(), locked_by = :worker, started_at = now(), updated_at = now()"
                f" WHERE {id_name} IN ("
                f"  SELECT {id_name} FROM {self._name}"
                "  WHERE status = 'pending' AND run_after <= now() AND attempts < max_attempts"
                f"  ORDER BY run_after, {id_name} LIMIT :limit"
                "  FOR UPDATE SKIP LOCKED"
                f") RETURNING {id_name}"
            ),
            {"worker": worker, "limit": limit, "working": self.working},
        )
        ids = list(result.scalars())
        await db.commit()
        if not ids:
            return []
        rows = await db.execute(
            select(self.model)
            .where(self.id_column.in_(ids))
            .execution_options(populate_existing=True)
        )
        claimed = list(rows.scalars())
        # Detached: a later rollback must not expire them
        for row in claimed:
            db.expunge(row)
        await db.rollback()
        return claimed

    def _id(self, row: M) -> uuid.UUID:
        return getattr(row, self.id_column.name)

    async def set_stage(self, db: AsyncSession, row_id: uuid.UUID, stage: str) -> None:
        await db.execute(
            update(self.model)
            .where(self.id_column == row_id, self.table.c.status == self.working)
            .values(stage=stage, updated_at=func.now())
        )
        await db.commit()

    async def finish(self, db: AsyncSession, row_id: uuid.UUID, status: str, **values: Any) -> None:
        await db.execute(
            update(self.model)
            .where(self.id_column == row_id, self.table.c.status == self.working)
            .values(
                status=status,
                stage=None,
                locked_at=None,
                locked_by=None,
                finished_at=func.now(),
                updated_at=func.now(),
                **values,
            )
        )
        await db.commit()

    async def fail(self, db: AsyncSession, row: M, error: str, *, retryable: bool) -> bool:
        """Retries later, or marks it as failed. Returns True if it will be retried."""
        await db.rollback()
        error = error[:MAX_ERROR_LENGTH]
        attempts = getattr(row, "attempts")
        if retryable and attempts < getattr(row, "max_attempts"):
            await db.execute(
                update(self.model)
                .where(self.id_column == self._id(row), self.table.c.status == self.working)
                .values(
                    status="pending",
                    stage=None,
                    locked_at=None,
                    locked_by=None,
                    run_after=func.now() + retry_delay(attempts),
                    last_error=error,
                    updated_at=func.now(),
                )
            )
            await db.commit()
            return True
        await self.finish(db, self._id(row), self.failed, last_error=error)
        return False

    async def recover_expired_leases(self, db: AsyncSession) -> int:
        result = await db.execute(
            text(
                f"UPDATE {self._name} SET"
                f" status = CASE WHEN attempts >= max_attempts THEN :failed ELSE 'pending' END,"
                " finished_at = CASE WHEN attempts >= max_attempts THEN now() END,"
                " stage = NULL, locked_at = NULL, locked_by = NULL, run_after = now(),"
                " last_error = 'The worker did not finish in time', updated_at = now()"
                " WHERE status = :working"
                " AND locked_at < now() - make_interval(secs => :lease)"
            ),
            {"lease": settings.job_lease_seconds, "working": self.working, "failed": self.failed},
        )
        await db.commit()
        return result.rowcount
