"""What is indexed and what is not, for the organization admins: coverage per type, the
items of each type with their state, and the actions to control it (reindex, exclude)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import (
    ColumnElement,
    Select,
    and_,
    case,
    cast,
    delete,
    exists,
    func,
    literal,
    or_,
    select,
    true,
    union_all,
    update,
)
from sqlalchemy import String as SAString
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.external_tables import comments, projects, task_events, tasks
from app.core.listing import SortOrder, contains, order_by
from app.core.pagination import PaginationParams
from app.modules.auth.dependencies import TenantContext
from app.modules.documents.models import Document, DocumentVersion, DocumentVersionStatus

from . import exclusions, jobs
from .admin_schemas import (
    ExcludedBy,
    IndexItem,
    IndexItemSort,
    IndexOverview,
    ItemStatus,
    TypeSummary,
)
from .models import (
    Chunk,
    ChunkEmbedding,
    ExclusionScope,
    IndexExclusion,
    IngestionJob,
    IngestionJobKind,
    IngestionJobStatus,
    SourceType,
)

LISTED_TYPES = (
    SourceType.PROJECT,
    SourceType.TASK,
    SourceType.TASK_HISTORY,
    SourceType.COMMENT,
    SourceType.DOCUMENT,
)

# Exclusion that covers the item itself, by type (a task history goes with its task)
SELF_SCOPE = {
    SourceType.PROJECT: ExclusionScope.PROJECT,
    SourceType.TASK: ExclusionScope.TASK,
    SourceType.TASK_HISTORY: ExclusionScope.TASK,
    SourceType.COMMENT: ExclusionScope.COMMENT,
    SourceType.DOCUMENT: ExclusionScope.DOCUMENT,
}


class ItemNotFound(Exception):
    pass


class ItemExcluded(Exception):
    pass


class ExclusionNotFound(Exception):
    pass


def _label(expression: ColumnElement, name: str):
    return expression.label(name)


def _match(table, source_type: SourceType, item_id) -> ColumnElement[bool]:
    """Rows of ``table`` (chunks, embeddings or jobs) that belong to an item."""
    column = {
        SourceType.PROJECT: table.project_id,
        SourceType.TASK: table.task_id,
        SourceType.TASK_HISTORY: table.task_id,
        SourceType.COMMENT: table.comment_id,
        SourceType.DOCUMENT: table.document_id,
    }[source_type]
    return and_(table.source_type == source_type, column == item_id)


class IndexAdminService:
    def __init__(self, db: AsyncSession, tenant: TenantContext):
        self.db = db
        self.tenant = tenant

    @property
    def organization_id(self) -> uuid.UUID:
        return self.tenant.organization_id

    # QUERIES

    def _entities(self, source_type: SourceType) -> Select:
        """The items of a type in the organization: id, title and where they live."""
        org = self.organization_id
        if source_type is SourceType.PROJECT:
            return select(
                projects.c.project_id.label("item_id"),
                projects.c.name.label("title"),
                cast(literal(None), SAString).label("subtitle"),
                projects.c.project_id.label("project_id"),
                cast(literal(None), PG_UUID).label("task_id"),
                projects.c.key.label("project_key"),
                cast(literal(None), SAString).label("task_identifier"),
                projects.c.updated_at.label("source_updated_at"),
            ).where(projects.c.organization_id == org)

        if source_type in (SourceType.TASK, SourceType.TASK_HISTORY):
            # The codes (project key, task identifier) are their own fields: the title is
            # only the name, so the page shows them once
            identifier = projects.c.key + literal("-") + cast(tasks.c.number, SAString)
            title = (
                tasks.c.title
                if source_type is SourceType.TASK
                else literal("Historial de ") + tasks.c.title
            )
            query = (
                select(
                    tasks.c.task_id.label("item_id"),
                    title.label("title"),
                    projects.c.name.label("subtitle"),
                    tasks.c.project_id.label("project_id"),
                    tasks.c.task_id.label("task_id"),
                    projects.c.key.label("project_key"),
                    identifier.label("task_identifier"),
                    tasks.c.updated_at.label("source_updated_at"),
                )
                .join(projects, projects.c.project_id == tasks.c.project_id)
                .where(tasks.c.organization_id == org)
            )
            if source_type is SourceType.TASK_HISTORY:
                query = query.where(
                    exists().where(task_events.c.task_id == tasks.c.task_id)
                )
            return query

        if source_type is SourceType.COMMENT:
            return (
                select(
                    comments.c.comment_id.label("item_id"),
                    func.left(func.replace(comments.c.body, "\n", " "), 100).label("title"),
                    projects.c.name.label("subtitle"),
                    comments.c.project_id.label("project_id"),
                    comments.c.task_id.label("task_id"),
                    projects.c.key.label("project_key"),
                    case(
                        (
                            tasks.c.task_id.is_not(None),
                            projects.c.key + literal("-") + cast(tasks.c.number, SAString),
                        ),
                        else_=None,
                    ).label("task_identifier"),
                    comments.c.updated_at.label("source_updated_at"),
                )
                .join(projects, projects.c.project_id == comments.c.project_id)
                .outerjoin(tasks, tasks.c.task_id == comments.c.task_id)
                .where(comments.c.organization_id == org)
            )

        return (
            select(
                Document.document_id.label("item_id"),
                Document.title.label("title"),
                func.coalesce(projects.c.name, literal("Organización")).label("subtitle"),
                Document.project_id.label("project_id"),
                Document.task_id.label("task_id"),
                projects.c.key.label("project_key"),
                case(
                    (
                        tasks.c.task_id.is_not(None),
                        projects.c.key + literal("-") + cast(tasks.c.number, SAString),
                    ),
                    else_=None,
                ).label("task_identifier"),
                Document.updated_at.label("source_updated_at"),
            )
            .outerjoin(projects, projects.c.project_id == Document.project_id)
            .outerjoin(tasks, tasks.c.task_id == Document.task_id)
            .where(Document.organization_id == org)
        )

    def _items(self, source_type: SourceType) -> Select:
        """The items of a type with their state in the index."""
        org = self.organization_id
        entities = self._entities(source_type).subquery("entity")
        item_id = entities.c.item_id

        chunk_count = (
            select(func.count(Chunk.chunk_id)).where(_match(Chunk, source_type, item_id))
        ).scalar_subquery()
        indexed_chunks = (
            select(func.count(ChunkEmbedding.embedding_id)).where(
                _match(ChunkEmbedding, source_type, item_id),
                ChunkEmbedding.embedding_model == settings.embedding_model_id,
            )
        ).scalar_subquery()
        indexed_at = (
            select(func.max(Chunk.created_at)).where(_match(Chunk, source_type, item_id))
        ).scalar_subquery()

        job = (
            select(IngestionJob.status.label("status"), IngestionJob.last_error.label("last_error"))
            .where(_match(IngestionJob, source_type, item_id))
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
            .correlate(entities)
            .lateral("job")
        )

        def excluded(scope: ExclusionScope, source_id) -> ColumnElement[bool]:
            return exists().where(
                IndexExclusion.organization_id == org,
                IndexExclusion.scope == scope,
                IndexExclusion.source_id == source_id,
            )

        # Itself, then the task that contains it, then its project. A project is only covered
        # by itself and a task (or its history) by itself or its project.
        whens = [(excluded(SELF_SCOPE[source_type], item_id), ExcludedBy.SELF.value)]
        if source_type in (SourceType.COMMENT, SourceType.DOCUMENT):
            whens.append((excluded(ExclusionScope.TASK, entities.c.task_id), ExcludedBy.TASK.value))
        if source_type is not SourceType.PROJECT:
            whens.append(
                (excluded(ExclusionScope.PROJECT, entities.c.project_id), ExcludedBy.PROJECT.value)
            )
        excluded_by = case(*whens, else_=None)

        return (
            select(
                literal(source_type.value).label("source_type"),
                item_id,
                entities.c.title,
                entities.c.subtitle,
                entities.c.project_id,
                entities.c.task_id,
                entities.c.project_key,
                entities.c.task_identifier,
                entities.c.source_updated_at,
                chunk_count.label("chunk_count"),
                indexed_chunks.label("indexed_chunks"),
                indexed_at.label("indexed_at"),
                job.c.status.label("job_status"),
                job.c.last_error.label("last_error"),
                excluded_by.label("excluded_by"),
            )
            .select_from(entities)
            .outerjoin(job, true())
        )

    @staticmethod
    def _with_status(items: Select) -> Select:
        subquery = items.subquery("item")
        status = case(
            (subquery.c.excluded_by.is_not(None), ItemStatus.EXCLUDED.value),
            (
                subquery.c.job_status.in_(
                    [IngestionJobStatus.PENDING.value, IngestionJobStatus.PROCESSING.value]
                ),
                ItemStatus.PENDING.value,
            ),
            (subquery.c.job_status == IngestionJobStatus.FAILED.value, ItemStatus.FAILED.value),
            (
                and_(
                    subquery.c.chunk_count > 0,
                    subquery.c.indexed_chunks >= subquery.c.chunk_count,
                ),
                ItemStatus.INDEXED.value,
            ),
            else_=ItemStatus.NOT_INDEXED.value,
        )
        return select(subquery, status.label("status")).subquery("with_status")

    # OVERVIEW

    async def overview(self) -> IndexOverview:
        types: list[TypeSummary] = []
        for source_type in LISTED_TYPES:
            statuses = self._with_status(self._items(source_type))
            rows = (
                await self.db.execute(
                    select(statuses.c.status, func.count()).group_by(statuses.c.status)
                )
            ).all()
            counts = {ItemStatus(status): count for status, count in rows}
            types.append(
                TypeSummary(
                    source_type=source_type,
                    total=sum(counts.values()),
                    indexed=counts.get(ItemStatus.INDEXED, 0),
                    pending=counts.get(ItemStatus.PENDING, 0),
                    failed=counts.get(ItemStatus.FAILED, 0),
                    not_indexed=counts.get(ItemStatus.NOT_INDEXED, 0),
                    excluded=counts.get(ItemStatus.EXCLUDED, 0),
                )
            )

        queue = (
            await self.db.execute(
                select(
                    func.count().filter(IngestionJob.status == IngestionJobStatus.PENDING),
                    func.count().filter(IngestionJob.status == IngestionJobStatus.PROCESSING),
                    func.count().filter(IngestionJob.status == IngestionJobStatus.FAILED),
                    func.max(IngestionJob.finished_at),
                ).where(IngestionJob.organization_id == self.organization_id)
            )
        ).one()
        return IndexOverview(
            types=types,
            pending_jobs=queue[0] + queue[1],
            failed_jobs=queue[2],
            last_job_finished_at=queue[3],
        )

    # LIST

    @staticmethod
    def _ordering(statuses, sort: IndexItemSort | None, order: SortOrder) -> list:
        tiebreakers = (statuses.c.source_type, statuses.c.item_id)
        if sort is None:
            return [statuses.c.source_updated_at.desc().nulls_last(), *tiebreakers]
        # Equal values keep the same order from one page to the next: by title, then by id
        rank = case(
            (statuses.c.status == ItemStatus.FAILED.value, 0),
            (statuses.c.status == ItemStatus.PENDING.value, 1),
            (statuses.c.status == ItemStatus.NOT_INDEXED.value, 2),
            (statuses.c.status == ItemStatus.INDEXED.value, 3),
            else_=4,
        )
        columns = {
            IndexItemSort.TYPE: (statuses.c.source_type, func.lower(statuses.c.title)),
            IndexItemSort.TITLE: (func.lower(statuses.c.title),),
            IndexItemSort.SCOPE: (
                statuses.c.project_key,
                statuses.c.task_identifier,
                func.lower(statuses.c.title),
            ),
            IndexItemSort.STATUS: (rank, func.lower(statuses.c.title)),
            IndexItemSort.CHUNKS: (statuses.c.chunk_count, func.lower(statuses.c.title)),
            IndexItemSort.INDEXED_AT: (statuses.c.indexed_at, func.lower(statuses.c.title)),
        }[sort]
        return order_by(columns, order, *tiebreakers)

    async def list_items(
        self,
        source_type: SourceType | None,
        *,
        status: ItemStatus | None,
        search: str | None,
        pagination: PaginationParams,
        sort: IndexItemSort | None = None,
        order: SortOrder = SortOrder.ASC,
    ) -> tuple[list[IndexItem], int]:
        """A page of items of one type, or of every type together (``source_type`` None).
        Sorted by ``sort``, or by the most recently changed when there is none."""
        types = LISTED_TYPES if source_type is None else (source_type,)
        parts = [self._with_status(self._items(listed)) for listed in types]
        statuses = (
            parts[0]
            if len(parts) == 1
            else union_all(*(select(part) for part in parts)).subquery("all_types")
        )
        where = [
            contains(
                search,
                statuses.c.title,
                statuses.c.subtitle,
                statuses.c.project_key,
                statuses.c.task_identifier,
            )
        ]
        if status is not None:
            where.append(statuses.c.status == status.value)

        total = (
            await self.db.execute(select(func.count()).select_from(statuses).where(*where))
        ).scalar_one()
        rows = (
            await self.db.execute(
                select(statuses)
                .where(*where)
                .order_by(*self._ordering(statuses, sort, order))
                .limit(pagination.limit)
                .offset(pagination.offset)
            )
        ).all()
        items = []
        for row in rows:
            row_type = SourceType(row.source_type)
            items.append(
                IndexItem(
                    source_type=row_type,
                    item_id=row.item_id,
                    title=row.title,
                    subtitle=row.subtitle,
                    project_id=row.project_id,
                    project_key=row.project_key,
                    task_identifier=row.task_identifier,
                    status=ItemStatus(row.status),
                    chunk_count=row.chunk_count,
                    indexed_at=row.indexed_at,
                    source_updated_at=row.source_updated_at,
                    last_error=row.last_error if row.status == ItemStatus.FAILED.value else None,
                    excluded_by=ExcludedBy(row.excluded_by) if row.excluded_by else None,
                    exclusion_scope=SELF_SCOPE[row_type],
                )
            )
        return items, total

    # ACTIONS

    async def _item_ids(self, source_type: SourceType, item_id: uuid.UUID) -> dict:
        """The columns a job of an item needs (also checks it exists in the organization)."""
        entities = self._entities(source_type).subquery("entity")
        row = (
            await self.db.execute(
                select(entities.c.item_id, entities.c.project_id, entities.c.task_id).where(
                    entities.c.item_id == item_id
                )
            )
        ).first()
        if row is None:
            raise ItemNotFound()
        columns: dict = {"organization_id": self.organization_id, "source_type": source_type}
        if source_type is SourceType.PROJECT:
            columns["project_id"] = row.project_id
        elif source_type in (SourceType.TASK, SourceType.TASK_HISTORY):
            columns.update(project_id=row.project_id, task_id=item_id)
        elif source_type is SourceType.COMMENT:
            task_id = (
                await self.db.execute(select(comments.c.task_id).where(comments.c.comment_id == item_id))
            ).scalar_one()
            columns.update(project_id=row.project_id, task_id=task_id, comment_id=item_id)
        else:
            columns.update(document_id=item_id, project_id=row.project_id, task_id=row.task_id)
        return columns

    async def reindex(self, source_type: SourceType, item_id: uuid.UUID) -> int:
        """Queues one item to be indexed again. Returns how many jobs were queued."""
        columns = await self._item_ids(source_type, item_id)
        if await exclusions.is_excluded(
            self.db,
            project_id=columns.get("project_id"),
            task_id=columns.get("task_id"),
            comment_id=columns.get("comment_id"),
            document_id=columns.get("document_id"),
        ):
            raise ItemExcluded()
        queued = await self._enqueue([columns])
        await self.db.commit()
        return queued

    async def reindex_pending(self, source_type: SourceType | None) -> int:
        """Queues everything that is not indexed or whose last job failed."""
        queued = 0
        for listed in LISTED_TYPES:
            if source_type is not None and listed is not source_type:
                continue
            statuses = self._with_status(self._items(listed))
            ids = (
                await self.db.execute(
                    select(statuses.c.item_id).where(
                        statuses.c.status.in_(
                            [ItemStatus.NOT_INDEXED.value, ItemStatus.FAILED.value]
                        )
                    )
                )
            ).scalars().all()
            queued += await self._enqueue(await self._columns_of(listed, ids))
        await self.db.commit()
        return queued

    async def reindex_many(self, items: Sequence[tuple[SourceType, uuid.UUID]]) -> tuple[int, int]:
        """Queues the given items. Returns (queued, skipped): excluded items, items already
        queued and items that do not exist in the organization are skipped."""
        wanted: dict[SourceType, set[uuid.UUID]] = {}
        for source_type, item_id in items:
            wanted.setdefault(source_type, set()).add(item_id)
        requested = sum(len(ids) for ids in wanted.values())

        queued = 0
        for source_type, ids in wanted.items():
            statuses = self._with_status(self._items(source_type))
            eligible = (
                await self.db.execute(
                    select(statuses.c.item_id).where(
                        statuses.c.item_id.in_(ids),
                        statuses.c.status.notin_(
                            [ItemStatus.EXCLUDED.value, ItemStatus.PENDING.value]
                        ),
                    )
                )
            ).scalars().all()
            queued += await self._enqueue(await self._columns_of(source_type, eligible))
        await self.db.commit()
        return queued, requested - queued

    async def _columns_of(self, source_type: SourceType, ids: Sequence[uuid.UUID]) -> list[dict]:
        """``_item_ids`` for many items at once."""
        if not ids:
            return []
        org = self.organization_id
        base = {"organization_id": org, "source_type": source_type}
        if source_type is SourceType.PROJECT:
            return [{**base, "project_id": i} for i in ids]
        if source_type in (SourceType.TASK, SourceType.TASK_HISTORY):
            rows = await self.db.execute(
                select(tasks.c.task_id, tasks.c.project_id).where(tasks.c.task_id.in_(ids))
            )
            return [{**base, "project_id": r.project_id, "task_id": r.task_id} for r in rows]
        if source_type is SourceType.COMMENT:
            rows = await self.db.execute(
                select(comments.c.comment_id, comments.c.project_id, comments.c.task_id).where(
                    comments.c.comment_id.in_(ids)
                )
            )
            return [
                {**base, "project_id": r.project_id, "task_id": r.task_id, "comment_id": r.comment_id}
                for r in rows
            ]
        return [{**base, "document_id": i} for i in ids]

    async def _enqueue(self, rows: list[dict]) -> int:
        """Queues the jobs of ``rows`` (columns of a job). Does not commit."""
        queued = 0
        sync_rows = [row for row in rows if row["source_type"] is not SourceType.DOCUMENT]
        for start in range(0, len(sync_rows), 500):
            batch = sync_rows[start : start + 500]
            await jobs.enqueue_sync_jobs(self.db, batch)
            queued += len(batch)
        for row in rows:
            if row["source_type"] is SourceType.DOCUMENT:
                queued += await self._enqueue_document(row["document_id"])
        return queued

    async def _enqueue_document(self, document_id: uuid.UUID) -> int:
        document = (
            await self.db.execute(select(Document).where(Document.document_id == document_id))
        ).scalar_one_or_none()
        if document is None or document.current_version_id is None:
            return 0
        active = (
            await self.db.execute(
                select(IngestionJob.ingestion_job_id).where(
                    IngestionJob.document_id == document_id,
                    IngestionJob.kind == IngestionJobKind.INGEST,
                    IngestionJob.status.in_(
                        [IngestionJobStatus.PENDING, IngestionJobStatus.PROCESSING]
                    ),
                )
            )
        ).first()
        if active is not None:
            return 0
        await self.db.execute(
            update(DocumentVersion)
            .where(DocumentVersion.document_version_id == document.current_version_id)
            .values(status=DocumentVersionStatus.PENDING)
        )
        await self.db.execute(
            insert(IngestionJob).values(
                organization_id=self.organization_id,
                source_type=SourceType.DOCUMENT,
                kind=IngestionJobKind.INGEST,
                document_id=document_id,
                document_version_id=document.current_version_id,
                project_id=document.project_id,
                task_id=document.task_id,
                created_by=self.tenant.user.user_id,
            )
        )
        return 1

    # EXCLUSIONS

    async def _scope_exists(self, scope: ExclusionScope, source_id: uuid.UUID) -> bool:
        org = self.organization_id
        queries = {
            ExclusionScope.PROJECT: select(projects.c.project_id).where(
                projects.c.project_id == source_id, projects.c.organization_id == org
            ),
            ExclusionScope.TASK: select(tasks.c.task_id).where(
                tasks.c.task_id == source_id, tasks.c.organization_id == org
            ),
            ExclusionScope.COMMENT: select(comments.c.comment_id).where(
                comments.c.comment_id == source_id, comments.c.organization_id == org
            ),
            ExclusionScope.DOCUMENT: select(Document.document_id).where(
                Document.document_id == source_id, Document.organization_id == org
            ),
        }
        return (await self.db.execute(queries[scope])).first() is not None

    async def exclude(self, scope: ExclusionScope, source_id: uuid.UUID) -> None:
        """Keeps a project, task, comment or document out of the index and removes what was
        indexed (also the queued jobs). A project covers everything inside it."""
        if not await self._scope_exists(scope, source_id):
            raise ItemNotFound()
        await self.db.execute(
            insert(IndexExclusion)
            .values(
                organization_id=self.organization_id,
                scope=scope,
                source_id=source_id,
                created_by=self.tenant.user.user_id,
            )
            .on_conflict_do_nothing(index_elements=["scope", "source_id"])
        )
        await exclusions.purge(self.db, scope, source_id)
        await self.db.commit()

    async def include(self, scope: ExclusionScope, source_id: uuid.UUID) -> int:
        """Removes an exclusion and queues what it covered. Whatever is still covered by
        another exclusion is skipped when the worker reaches it."""
        deleted = await self.db.execute(
            delete(IndexExclusion)
            .where(
                IndexExclusion.organization_id == self.organization_id,
                IndexExclusion.scope == scope,
                IndexExclusion.source_id == source_id,
            )
            .returning(IndexExclusion.exclusion_id)
        )
        if deleted.first() is None:
            raise ExclusionNotFound()
        queued = await self._enqueue(await self._covered_rows(scope, source_id))
        await self.db.commit()
        return queued

    async def _covered_rows(self, scope: ExclusionScope, source_id: uuid.UUID) -> list[dict]:
        """Job columns of everything an exclusion covers."""
        org = self.organization_id
        rows: list[dict] = []

        def sync_row(source_type: SourceType, **ids) -> dict:
            return {"organization_id": org, "source_type": source_type, **ids}

        if scope is ExclusionScope.PROJECT:
            rows.append(sync_row(SourceType.PROJECT, project_id=source_id))
            task_rows = await self.db.execute(
                select(tasks.c.task_id).where(tasks.c.project_id == source_id)
            )
            task_ids = list(task_rows.scalars())
            with_events = set(
                (
                    await self.db.execute(
                        select(task_events.c.task_id)
                        .where(task_events.c.project_id == source_id)
                        .distinct()
                    )
                ).scalars()
            )
            for task_id in task_ids:
                rows.append(sync_row(SourceType.TASK, project_id=source_id, task_id=task_id))
                if task_id in with_events:
                    rows.append(
                        sync_row(SourceType.TASK_HISTORY, project_id=source_id, task_id=task_id)
                    )
            comment_rows = await self.db.execute(
                select(comments.c.comment_id, comments.c.task_id).where(
                    comments.c.project_id == source_id
                )
            )
            for comment in comment_rows:
                rows.append(
                    sync_row(
                        SourceType.COMMENT,
                        project_id=source_id,
                        task_id=comment.task_id,
                        comment_id=comment.comment_id,
                    )
                )
            document_filter = Document.project_id == source_id
        elif scope is ExclusionScope.TASK:
            project_id = (
                await self.db.execute(select(tasks.c.project_id).where(tasks.c.task_id == source_id))
            ).scalar_one_or_none()
            if project_id is None:
                return []
            rows.append(sync_row(SourceType.TASK, project_id=project_id, task_id=source_id))
            has_events = (
                await self.db.execute(
                    select(task_events.c.event_id).where(task_events.c.task_id == source_id).limit(1)
                )
            ).first()
            if has_events:
                rows.append(
                    sync_row(SourceType.TASK_HISTORY, project_id=project_id, task_id=source_id)
                )
            for comment_id in (
                await self.db.execute(
                    select(comments.c.comment_id).where(comments.c.task_id == source_id)
                )
            ).scalars():
                rows.append(
                    sync_row(
                        SourceType.COMMENT,
                        project_id=project_id,
                        task_id=source_id,
                        comment_id=comment_id,
                    )
                )
            document_filter = Document.task_id == source_id
        elif scope is ExclusionScope.COMMENT:
            comment = (
                await self.db.execute(
                    select(comments.c.project_id, comments.c.task_id).where(
                        comments.c.comment_id == source_id
                    )
                )
            ).first()
            if comment is not None:
                rows.append(
                    sync_row(
                        SourceType.COMMENT,
                        project_id=comment.project_id,
                        task_id=comment.task_id,
                        comment_id=source_id,
                    )
                )
            return rows
        else:
            return [sync_row(SourceType.DOCUMENT, document_id=source_id)]

        for document_id in (
            await self.db.execute(select(Document.document_id).where(document_filter))
        ).scalars():
            rows.append(sync_row(SourceType.DOCUMENT, document_id=document_id))
        return rows
