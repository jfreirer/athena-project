"""Background worker of rag-api: synchronizes the index with core, processes the
ingestion queue and removes orphan files from the storage.

    uv run python -m app.worker            # runs until SIGINT / SIGTERM
    uv run python -m app.worker --once     # one pass (useful by hand)
    uv run python -m app.worker --backfill # re-read every row of core first

Several workers can run at the same time: jobs are taken with SKIP LOCKED and
each polling cursor is locked while it is read.
"""

import argparse
import asyncio
import datetime
import logging
import signal
import time

from app.core import runtime_settings
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.llm import LLM, get_llm
from app.core.storage import StorageBackend, get_storage
from app.modules.bug_resolution import queue as suggestions
from app.modules.bug_resolution.bugs import BugSource, get_bug_source
from app.modules.bug_resolution.generation import generate as generate_suggestion
from app.modules.documents.maintenance import collect_orphans
from app.modules.estimates.effort import EffortSource, get_effort_source
from app.modules.indexing import jobs
from app.modules.indexing.embeddings import Embedder, get_embedder
from app.modules.indexing.ingest import process_document_job
from app.modules.indexing.sync import poll_core, process_sync_jobs, reset_cursors
from app.modules.planning import generation as planning
from app.modules.planning.service import delete_expired_drafts
from app.modules.planning.structure import StructureSource, get_structure_source

logger = logging.getLogger("app.worker")

# Document jobs taken per pass (each one may embed many chunks)
DOCUMENT_JOBS_PER_PASS = 2
# Bug resolution proposals per pass (each one calls the LLM)
SUGGESTIONS_PER_PASS = 2
# Project plannings per pass (each one calls the LLM)
PLAN_DRAFTS_PER_PASS = 1


class Worker:
    def __init__(
        self,
        storage: StorageBackend,
        embedder: Embedder,
        llm: LLM | None = None,
        bugs: BugSource | None = None,
        structure: StructureSource | None = None,
        effort: EffortSource | None = None,
    ):
        self.storage = storage
        self.embedder = embedder
        # Created on first use: a worker without LLM work never needs it
        self._llm = llm
        self.bugs = bugs or get_bug_source()
        self.structure = structure or get_structure_source()
        self.effort = effort or get_effort_source()
        self.id = jobs.worker_id()
        self.next_sync = 0.0
        self.next_gc = 0.0
        self.stopping = asyncio.Event()

    @property
    def llm(self) -> LLM:
        if self._llm is None:
            self._llm = get_llm()
        return self._llm

    async def run_once(self) -> int:
        """One pass. Returns how much work was done (0: idle)."""
        done = 0
        now = time.monotonic()
        async with AsyncSessionLocal() as db:
            recovered = await jobs.recover_expired_leases(db)
            recovered += await suggestions.recover_expired_leases(db)
            recovered += await planning.queue.recover_expired_leases(db)
            if recovered:
                logger.warning("Recovered %d jobs with an expired lease", recovered)

            # Reads the settings the superadmin may have changed (API key, automatic indexing)
            automatic = (await runtime_settings.refresh(db)).auto_indexing
            # With automatic indexing off nothing new is queued: what is already queued (by an
            # admin) is still processed below, and the cursors wait for it to be turned on
            if automatic and now >= self.next_sync:
                changed = await poll_core(db)
                if changed:
                    logger.info("Polling read %d changed rows of core", changed)
                self.next_sync = now + settings.sync_interval_seconds

            for job in await jobs.claim_jobs(
                db, worker=self.id, limit=DOCUMENT_JOBS_PER_PASS, documents=True
            ):
                await process_document_job(db, self.storage, self.embedder, job)
                done += 1

            claimed = await jobs.claim_jobs(
                db, worker=self.id, limit=settings.worker_sync_batch_size, documents=False
            )
            if claimed:
                await process_sync_jobs(db, self.embedder, claimed)
                done += len(claimed)

            for suggestion in await suggestions.claim(
                db, worker=self.id, limit=SUGGESTIONS_PER_PASS
            ):
                await generate_suggestion(db, self.embedder, self.llm, self.bugs, suggestion)
                done += 1

            for draft in await planning.queue.claim(db, worker=self.id, limit=PLAN_DRAFTS_PER_PASS):
                await planning.generate(
                    db, self.embedder, self.llm, self.structure, self.effort, draft
                )
                done += 1

            if now >= self.next_gc:
                deleted = await collect_orphans(
                    db,
                    self.storage,
                    grace=datetime.timedelta(hours=settings.storage_gc_grace_hours),
                )
                if deleted:
                    logger.info("Deleted %d orphan objects", len(deleted))
                expired = await delete_expired_drafts(db)
                if expired:
                    logger.info("Deleted %d expired plan drafts", expired)
                self.next_gc = now + settings.storage_gc_interval_hours * 3600
        return done

    async def run(self) -> None:
        logger.info("Worker %s started", self.id)
        while not self.stopping.is_set():
            try:
                done = await self.run_once()
            except Exception:
                logger.exception("Worker pass failed")
                done = 0
            if not done:
                try:
                    await asyncio.wait_for(self.stopping.wait(), settings.worker_idle_seconds)
                except TimeoutError:
                    pass
        logger.info("Worker %s stopped", self.id)


async def main(*, once: bool, backfill: bool) -> None:
    worker = Worker(get_storage(), get_embedder())
    if backfill:
        async with AsyncSessionLocal() as db:
            await reset_cursors(db)
        logger.info("Cursors reset: the next pass reads every row of core")
    if once:
        await worker.run_once()
        return
    loop = asyncio.get_running_loop()
    for signal_number in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signal_number, worker.stopping.set)
    await worker.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="rag-api worker")
    parser.add_argument("--once", action="store_true", help="run a single pass")
    parser.add_argument("--backfill", action="store_true", help="re-read every row of core")
    arguments = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    asyncio.run(main(once=arguments.once, backfill=arguments.backfill))
