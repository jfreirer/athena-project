"""Data access of documents, versions and folders. Only flushes: the caller commits."""

import datetime
import uuid
from collections.abc import Iterable, Sequence

from sqlalchemy import (
    Select,
    String,
    cast,
    delete,
    func,
    literal,
    or_,
    select,
    text,
    true,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.core.external_tables import projects, tasks, users
from app.core.listing import Sorting, contains, order_by
from app.modules.indexing.models import (
    ExclusionScope,
    IndexExclusion,
    IngestionJob,
    IngestionJobKind,
    IngestionJobStatus,
)

from .models import Document, DocumentScope, DocumentVersion, DocumentVersionStatus, Folder
from .schemas import DocumentSort, UserRefRead

SORT_COLUMNS = {
    DocumentSort.TITLE: (func.lower(Document.title),),
    DocumentSort.CREATED_AT: (Document.created_at,),
    DocumentSort.UPDATED_AT: (Document.updated_at,),
}


class DocumentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # DOCUMENTS

    async def get(
        self, document_id: uuid.UUID, organization_id: uuid.UUID, *, lock: bool = False
    ) -> Document | None:
        query = select(Document).where(
            Document.document_id == document_id, Document.organization_id == organization_id
        )
        if lock:
            # Serializes the uploads of new versions of the same document
            query = query.with_for_update()
        return (await self.db.execute(query)).scalar_one_or_none()

    @staticmethod
    def _folder_tree(folder_id: uuid.UUID) -> Select:
        """Ids of a folder and of every folder below it."""
        tree = select(Folder.folder_id).where(Folder.folder_id == folder_id).cte(recursive=True)
        child = aliased(Folder)
        tree = tree.union_all(select(child.folder_id).where(child.parent_id == tree.c.folder_id))
        return select(tree.c.folder_id)

    @staticmethod
    def _search(search: str | None):
        """Text search over what a document shows: its title, description and file name, and
        the code of its project ("ATH") or of its task ("ATH-12"). No filter when empty."""
        if not (search and search.strip()):
            return true()
        by_project = Document.project_id.in_(
            select(projects.c.project_id).where(contains(search, projects.c.key))
        )
        by_task = Document.task_id.in_(
            select(tasks.c.task_id)
            .join(projects, projects.c.project_id == tasks.c.project_id)
            .where(contains(search, projects.c.key + literal("-") + cast(tasks.c.number, String)))
        )
        by_file = Document.current_version_id.in_(
            select(DocumentVersion.document_version_id).where(
                contains(search, DocumentVersion.original_filename)
            )
        )
        return or_(
            contains(search, Document.title, Document.description), by_project, by_task, by_file
        )

    def _listing(
        self,
        organization_id: uuid.UUID,
        *,
        visible_project_ids: list[uuid.UUID] | None,
        scope: Sequence[DocumentScope] | None,
        project_id: uuid.UUID | None,
        task_id: uuid.UUID | None,
        folder_id: uuid.UUID | None,
        root_only: bool,
        search: str | None,
        subfolders: bool = False,
    ) -> Select:
        query = select(Document).where(
            Document.organization_id == organization_id,
            self._search(search),
        )
        # None: every project is visible (organization admins)
        if visible_project_ids is not None:
            query = query.where(
                or_(Document.project_id.is_(None), Document.project_id.in_(visible_project_ids))
            )
        if scope:
            query = query.where(Document.scope.in_(scope))
        if project_id is not None:
            query = query.where(Document.project_id == project_id)
        if task_id is not None:
            query = query.where(Document.task_id == task_id)
        if folder_id is not None:
            # A folder lists what is in it and, with ``subfolders``, in the folders below it
            query = query.where(
                Document.folder_id.in_(self._folder_tree(folder_id))
                if subfolders
                else Document.folder_id == folder_id
            )
        elif root_only:
            query = query.where(Document.folder_id.is_(None))
        return query

    async def list(
        self,
        organization_id: uuid.UUID,
        *,
        sorting: Sorting[DocumentSort],
        limit: int,
        offset: int,
        **filters,
    ) -> tuple[Sequence[Document], int]:
        query = self._listing(organization_id, **filters)
        total = (
            await self.db.execute(select(func.count()).select_from(query.subquery()))
        ).scalar_one()
        rows = await self.db.execute(
            query.order_by(
                *order_by(SORT_COLUMNS[sorting.sort], sorting.order, Document.document_id)
            )
            .limit(limit)
            .offset(offset)
        )
        return rows.scalars().all(), total

    async def stats(
        self,
        organization_id: uuid.UUID,
        *,
        visible_project_ids: list[uuid.UUID] | None,
        scope: Sequence[DocumentScope] | None,
        project_id: uuid.UUID | None,
        folder_id: uuid.UUID | None,
        root_only: bool,
        subfolders: bool,
        recent_since: datetime.datetime,
    ):
        """Totals over the documents of ``_listing`` (one query), plus the folders."""
        listing = self._listing(
            organization_id,
            visible_project_ids=visible_project_ids,
            scope=scope,
            project_id=project_id,
            task_id=None,
            folder_id=folder_id,
            root_only=root_only,
            subfolders=subfolders,
            search=None,
        ).subquery()
        status = DocumentVersion.status
        excluded = (
            select(IndexExclusion.exclusion_id)
            .where(
                or_(
                    (IndexExclusion.scope == ExclusionScope.DOCUMENT)
                    & (IndexExclusion.source_id == listing.c.document_id),
                    (IndexExclusion.scope == ExclusionScope.TASK)
                    & (IndexExclusion.source_id == listing.c.task_id),
                    (IndexExclusion.scope == ExclusionScope.PROJECT)
                    & (IndexExclusion.source_id == listing.c.project_id),
                )
            )
            .exists()
        )
        row = (
            await self.db.execute(
                select(
                    func.count(listing.c.document_id),
                    func.coalesce(func.sum(DocumentVersion.size_bytes), 0),
                    func.count().filter(status == DocumentVersionStatus.INDEXED),
                    func.count().filter(status == DocumentVersionStatus.NOT_INDEXED),
                    func.count().filter(
                        status.in_(
                            [DocumentVersionStatus.PENDING, DocumentVersionStatus.PROCESSING]
                        )
                    ),
                    func.count().filter(status == DocumentVersionStatus.FAILED),
                    func.count().filter(excluded),
                    func.count().filter(listing.c.created_at >= recent_since),
                    func.max(listing.c.updated_at),
                )
                .select_from(listing)
                .outerjoin(
                    DocumentVersion,
                    DocumentVersion.document_version_id == listing.c.current_version_id,
                )
            )
        ).one()
        versions = (
            await self.db.execute(
                select(func.count())
                .select_from(DocumentVersion)
                .join(listing, listing.c.document_id == DocumentVersion.document_id)
            )
        ).scalar_one()
        folders_query = select(func.count()).select_from(Folder).where(
            Folder.organization_id == organization_id
        )
        if folder_id is not None:
            # The folders below the selected one
            folders_query = folders_query.where(
                Folder.folder_id.in_(self._folder_tree(folder_id)),
                Folder.folder_id != folder_id,
            )
        elif project_id is not None:
            folders_query = folders_query.where(Folder.project_id == project_id)
        elif scope and set(scope) == {DocumentScope.ORGANIZATION}:
            folders_query = folders_query.where(Folder.project_id.is_(None))
        elif scope and DocumentScope.ORGANIZATION not in scope:
            folders_query = folders_query.where(Folder.project_id.is_not(None))
        if visible_project_ids is not None:
            folders_query = folders_query.where(
                or_(Folder.project_id.is_(None), Folder.project_id.in_(visible_project_ids))
            )
        folders = (await self.db.execute(folders_query)).scalar_one()
        return row, versions, folders

    async def counts(
        self, organization_id: uuid.UUID, *, visible_project_ids: list[uuid.UUID] | None
    ):
        """How many documents the user sees: in all, of the organization, by project (the
        documents of its tasks included) and, directly, by folder."""
        listing = self._listing(
            organization_id,
            visible_project_ids=visible_project_ids,
            scope=None,
            project_id=None,
            task_id=None,
            folder_id=None,
            root_only=False,
            search=None,
        ).subquery()
        total, organization = (
            await self.db.execute(
                select(
                    func.count(listing.c.document_id),
                    func.count().filter(listing.c.project_id.is_(None)),
                ).select_from(listing)
            )
        ).one()
        by_project = (
            await self.db.execute(
                select(listing.c.project_id, func.count())
                .where(listing.c.project_id.is_not(None))
                .group_by(listing.c.project_id)
            )
        ).all()
        by_folder = (
            await self.db.execute(
                select(listing.c.folder_id, func.count())
                .where(listing.c.folder_id.is_not(None))
                .group_by(listing.c.folder_id)
            )
        ).all()
        return total, organization, dict(by_project), dict(by_folder)

    async def delete(self, document: Document) -> None:
        await self.db.execute(delete(Document).where(Document.document_id == document.document_id))

    # VERSIONS

    async def get_version(
        self, document_version_id: uuid.UUID, document_id: uuid.UUID
    ) -> DocumentVersion | None:
        result = await self.db.execute(
            select(DocumentVersion).where(
                DocumentVersion.document_version_id == document_version_id,
                DocumentVersion.document_id == document_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_versions(
        self, version_ids: Iterable[uuid.UUID]
    ) -> dict[uuid.UUID, DocumentVersion]:
        ids = set(version_ids)
        if not ids:
            return {}
        result = await self.db.execute(
            select(DocumentVersion).where(DocumentVersion.document_version_id.in_(ids))
        )
        return {version.document_version_id: version for version in result.scalars()}

    async def list_versions(self, document_id: uuid.UUID) -> Sequence[DocumentVersion]:
        result = await self.db.execute(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number.desc())
        )
        return result.scalars().all()

    async def next_version_number(self, document_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.coalesce(func.max(DocumentVersion.version_number), 0)).where(
                DocumentVersion.document_id == document_id
            )
        )
        return result.scalar_one() + 1

    async def storage_keys(self, document_id: uuid.UUID) -> list[str]:
        result = await self.db.execute(
            select(DocumentVersion.storage_key).where(DocumentVersion.document_id == document_id)
        )
        return list(result.scalars())

    async def has_active_ingestion(self, document_id: uuid.UUID) -> bool:
        """Whether an ingestion of the document is queued or running."""
        result = await self.db.execute(
            select(IngestionJob.ingestion_job_id)
            .where(
                IngestionJob.document_id == document_id,
                IngestionJob.kind == IngestionJobKind.INGEST,
                IngestionJob.status.in_(
                    [IngestionJobStatus.PENDING, IngestionJobStatus.PROCESSING]
                ),
            )
            .limit(1)
        )
        return result.first() is not None

    async def mark_version_pending(self, version_id: uuid.UUID) -> None:
        await self.db.execute(
            update(DocumentVersion)
            .where(DocumentVersion.document_version_id == version_id)
            .values(status=DocumentVersionStatus.PENDING)
        )

    async def cancel_pending_ingestion(self, document_id: uuid.UUID) -> None:
        """Pending ingestion of older versions is useless once a new one arrives.
        Jobs already processing finish (the worker checks the current version)."""
        await self.db.execute(
            update(IngestionJob)
            .where(
                IngestionJob.document_id == document_id,
                IngestionJob.kind == IngestionJobKind.INGEST,
                IngestionJob.status == IngestionJobStatus.PENDING,
            )
            .values(status=IngestionJobStatus.CANCELLED, finished_at=func.now())
        )

    # FOLDERS

    async def get_folder(self, folder_id: uuid.UUID, organization_id: uuid.UUID) -> Folder | None:
        result = await self.db.execute(
            select(Folder).where(
                Folder.folder_id == folder_id, Folder.organization_id == organization_id
            )
        )
        return result.scalar_one_or_none()

    async def list_folders(
        self, organization_id: uuid.UUID, project_id: uuid.UUID | None
    ) -> Sequence[Folder]:
        result = await self.db.execute(
            select(Folder)
            .where(
                Folder.organization_id == organization_id,
                Folder.project_id.is_(None)
                if project_id is None
                else Folder.project_id == project_id,
            )
            .order_by(func.lower(Folder.name), Folder.folder_id)
        )
        return result.scalars().all()

    async def ancestor_ids(self, folder_id: uuid.UUID) -> set[uuid.UUID]:
        """The folder and all its ancestors."""
        result = await self.db.execute(
            text(
                "WITH RECURSIVE ancestors(folder_id, parent_id) AS ("
                " SELECT folder_id, parent_id FROM rag.folders WHERE folder_id = :folder_id"
                " UNION"
                " SELECT f.folder_id, f.parent_id FROM rag.folders f"
                " JOIN ancestors a ON f.folder_id = a.parent_id"
                ") SELECT folder_id FROM ancestors"
            ),
            {"folder_id": folder_id},
        )
        return set(result.scalars())

    async def folder_has_content(self, folder_id: uuid.UUID) -> bool:
        subfolder = select(Folder.folder_id).where(Folder.parent_id == folder_id).limit(1)
        document = select(Document.document_id).where(Document.folder_id == folder_id).limit(1)
        result = await self.db.execute(
            select(subfolder.exists().label("folders"), document.exists().label("documents"))
        )
        folders, documents = result.one()
        return folders or documents

    async def delete_folder(self, folder: Folder) -> None:
        await self.db.execute(delete(Folder).where(Folder.folder_id == folder.folder_id))

    # CORE (read only)

    async def get_task_project(
        self, task_id: uuid.UUID, organization_id: uuid.UUID
    ) -> uuid.UUID | None:
        result = await self.db.execute(
            select(tasks.c.project_id).where(
                tasks.c.task_id == task_id, tasks.c.organization_id == organization_id
            )
        )
        return result.scalar_one_or_none()

    async def get_codes(
        self, documents: Iterable[Document]
    ) -> tuple[dict[uuid.UUID, str], dict[uuid.UUID, str]]:
        """Project keys and task identifiers of some documents, by project id and task id."""
        project_ids = {d.project_id for d in documents if d.project_id is not None}
        task_ids = {d.task_id for d in documents if d.task_id is not None}
        keys: dict[uuid.UUID, str] = {}
        identifiers: dict[uuid.UUID, str] = {}
        if project_ids:
            rows = await self.db.execute(
                select(projects.c.project_id, projects.c.key).where(
                    projects.c.project_id.in_(project_ids)
                )
            )
            keys = {row.project_id: row.key for row in rows}
        if task_ids:
            rows = await self.db.execute(
                select(tasks.c.task_id, projects.c.key, tasks.c.number)
                .join(projects, projects.c.project_id == tasks.c.project_id)
                .where(tasks.c.task_id.in_(task_ids))
            )
            identifiers = {row.task_id: f"{row.key}-{row.number}" for row in rows}
        return keys, identifiers

    async def get_user_refs(
        self, user_ids: Iterable[uuid.UUID | None]
    ) -> dict[uuid.UUID, UserRefRead]:
        ids = {user_id for user_id in user_ids if user_id is not None}
        if not ids:
            return {}
        result = await self.db.execute(
            select(users.c.user_id, users.c.email, users.c.full_name).where(
                users.c.user_id.in_(ids)
            )
        )
        return {
            row.user_id: UserRefRead(user_id=row.user_id, email=row.email, full_name=row.full_name)
            for row in result
        }
