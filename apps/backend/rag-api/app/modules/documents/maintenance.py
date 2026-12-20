"""Orphan collector of the object storage.

Objects without a row in ``rag.document_versions`` appear when a document is
deleted by a cascade from core (a project or a task is deleted in domain-api), when
deleting the objects of a deleted document fails, or when the commit of an upload
fails. The collector deletes those older than a grace period (so uploads in
progress, stored before their commit, are never touched).

Run it periodically (the worker will) or by hand::

    uv run python -m app.modules.documents.maintenance
"""

import asyncio
import datetime
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.storage import StorageBackend, get_storage

from .models import DocumentVersion

logger = logging.getLogger(__name__)

STORAGE_PREFIX = "orgs/"
BATCH_SIZE = 1000


async def collect_orphans(
    db: AsyncSession,
    storage: StorageBackend,
    *,
    grace: datetime.timedelta,
    now: datetime.datetime | None = None,
) -> list[str]:
    """Deletes the unreferenced objects older than ``grace``. Returns their keys."""
    cutoff = (now or datetime.datetime.now(datetime.UTC)) - grace
    deleted: list[str] = []
    candidates: list[str] = []

    async def flush() -> None:
        referenced = set(
            (
                await db.execute(
                    select(DocumentVersion.storage_key).where(
                        DocumentVersion.storage_key.in_(candidates)
                    )
                )
            ).scalars()
        )
        for key in candidates:
            if key not in referenced:
                await storage.delete(key)
                deleted.append(key)
        candidates.clear()

    async for stored in storage.list_objects(STORAGE_PREFIX):
        if stored.last_modified < cutoff:
            candidates.append(stored.key)
            if len(candidates) >= BATCH_SIZE:
                await flush()
    if candidates:
        await flush()

    for key in deleted:
        logger.info("Deleted orphan object %s", key)
    return deleted


async def main() -> None:
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        deleted = await collect_orphans(
            db,
            get_storage(),
            grace=datetime.timedelta(hours=settings.storage_gc_grace_hours),
        )
    print(f"Deleted {len(deleted)} orphan object(s)")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
