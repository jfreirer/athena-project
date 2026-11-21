"""Documents of the organization, of its projects and of its tasks, their versions
(files in the object storage) and their folders.

The services only flush; the router commits. Files are uploaded after the rows are
flushed (so database errors are found before uploading) and before the commit; the
objects of deleted documents are removed by the router after the commit. Any
object left behind by a failure is removed by the orphan collector.
"""

import asyncio
import datetime
import uuid
from collections.abc import Sequence
from pathlib import PurePath
from typing import BinaryIO, Protocol

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import runtime_settings
from app.core.config import settings
from app.core.listing import Sorting
from app.core.storage import StorageBackend, document_version_key
from app.modules.auth.access import ContentAccess
from app.modules.auth.dependencies import TenantContext
from app.modules.indexing.exclusions import excluded_documents
from app.modules.indexing.models import IngestionJob, IngestionJobKind, SourceType

from .exceptions import (
    DocumentNotFound,
    DocumentVersionNotFound,
    FolderCycle,
    FolderNameAlreadyExists,
    FolderNotEmpty,
    FolderNotFound,
    InvalidFolder,
    NotAllowed,
    ProjectNotFound,
    TaskNotFound,
    UnchangedFile,
)
from .files import InspectedFile, inspect_file
from .models import (
    MAX_TITLE_LENGTH,
    Document,
    DocumentScope,
    DocumentVersion,
    DocumentVersionStatus,
    Folder,
)
from .repository import DocumentRepository
from .schemas import (
    DocumentCountsRead,
    DocumentCreate,
    DocumentRead,
    DocumentSort,
    DocumentStatsRead,
    DocumentUpdate,
    DocumentVersionRead,
    DownloadLink,
    FolderCreate,
    FolderRead,
    FolderUpdate,
    UserRefRead,
)


# "Recent" for the figures of the documents
RECENT_DAYS = 30


class Upload(Protocol):
    """An uploaded file (FastAPI's UploadFile)."""

    filename: str | None
    file: BinaryIO


def version_read(
    version: DocumentVersion, users: dict[uuid.UUID, UserRefRead]
) -> DocumentVersionRead:
    return DocumentVersionRead(
        document_version_id=version.document_version_id,
        version_number=version.version_number,
        original_filename=version.original_filename,
        mime_type=version.mime_type,
        size_bytes=version.size_bytes,
        checksum_sha256=version.checksum_sha256,
        status=version.status,
        indexed_at=version.indexed_at,
        created_by=users.get(version.created_by) if version.created_by else None,
        created_at=version.created_at,
    )


def folder_read(folder: Folder) -> FolderRead:
    return FolderRead(
        folder_id=folder.folder_id,
        project_id=folder.project_id,
        parent_id=folder.parent_id,
        name=folder.name,
        created_at=folder.created_at,
        updated_at=folder.updated_at,
    )


async def _inspect(upload: Upload) -> InspectedFile:
    # Reads the whole file: off the event loop
    return await asyncio.to_thread(
        inspect_file,
        upload.file,
        upload.filename,
        max_bytes=settings.storage_max_upload_bytes,
        allowed_types=settings.storage_allowed_mime_types,
    )


class DocumentService:
    def __init__(self, db: AsyncSession, storage: StorageBackend, tenant: TenantContext):
        self.db = db
        self.storage = storage
        self.tenant = tenant
        self.repository = DocumentRepository(db)
        self.access = ContentAccess(db, tenant)

    @property
    def organization_id(self) -> uuid.UUID:
        return self.tenant.organization_id

    @property
    def user_id(self) -> uuid.UUID:
        return self.tenant.user.user_id

    # READS

    async def _reads(self, documents: list[Document]) -> list[DocumentRead]:
        versions = await self.repository.get_versions(
            document.current_version_id for document in documents if document.current_version_id
        )
        users = await self.repository.get_user_refs(
            [
                *(
                    user
                    for document in documents
                    for user in (document.created_by, document.updated_by)
                ),
                *(version.created_by for version in versions.values()),
            ]
        )
        excluded = await excluded_documents(self.db, documents)
        keys, identifiers = await self.repository.get_codes(documents)
        return [
            DocumentRead(
                document_id=document.document_id,
                scope=document.scope,
                project_id=document.project_id,
                task_id=document.task_id,
                project_key=keys.get(document.project_id) if document.project_id else None,
                task_identifier=identifiers.get(document.task_id) if document.task_id else None,
                folder_id=document.folder_id,
                title=document.title,
                description=document.description,
                current_version=(
                    version_read(versions[document.current_version_id], users)
                    if document.current_version_id in versions
                    else None
                ),
                indexed_version_id=document.indexed_version_id,
                excluded=document.document_id in excluded,
                created_by=users.get(document.created_by) if document.created_by else None,
                updated_by=users.get(document.updated_by) if document.updated_by else None,
                created_at=document.created_at,
                updated_at=document.updated_at,
            )
            for document in documents
        ]

    async def _read(self, document: Document) -> DocumentRead:
        await self.db.refresh(document)
        [read] = await self._reads([document])
        return read

    async def _visible(
        self, document_id: uuid.UUID, *, write: bool = False, lock: bool = False
    ) -> Document:
        document = await self.repository.get(document_id, self.organization_id, lock=lock)
        if document is None or not await self.access.can_read(document.project_id):
            raise DocumentNotFound()
        if write and not await self.access.can_write(document.project_id):
            raise NotAllowed()
        return document

    async def list(
        self,
        *,
        sorting: Sorting[DocumentSort],
        limit: int,
        offset: int,
        visible_project_ids: list[uuid.UUID],
        **filters,
    ) -> tuple[list[DocumentRead], int]:
        documents, total = await self.repository.list(
            self.organization_id,
            sorting=sorting,
            limit=limit,
            offset=offset,
            visible_project_ids=None if self.access.is_organization_admin else visible_project_ids,
            **filters,
        )
        return await self._reads(list(documents)), total

    async def stats(
        self,
        *,
        visible_project_ids: list[uuid.UUID],
        scope: Sequence[DocumentScope] | None,
        project_id: uuid.UUID | None,
        folder_id: uuid.UUID | None = None,
        root_only: bool = False,
        subfolders: bool = False,
    ) -> DocumentStatsRead:
        row, versions, folders = await self.repository.stats(
            self.organization_id,
            visible_project_ids=None if self.access.is_organization_admin else visible_project_ids,
            scope=scope,
            project_id=project_id,
            folder_id=folder_id,
            root_only=root_only,
            subfolders=subfolders,
            recent_since=datetime.datetime.now(datetime.UTC)
            - datetime.timedelta(days=RECENT_DAYS),
        )
        (documents, size, indexed, not_indexed, in_progress, failed, excluded, recent, last) = row
        return DocumentStatsRead(
            documents=documents,
            folders=folders,
            size_bytes=size,
            versions=versions,
            indexed=indexed,
            not_indexed=not_indexed,
            in_progress=in_progress,
            failed=failed,
            excluded=excluded,
            recent=recent,
            recent_days=RECENT_DAYS,
            last_updated_at=last,
        )

    async def counts(self, *, visible_project_ids: list[uuid.UUID]) -> DocumentCountsRead:
        total, organization, projects, folders = await self.repository.counts(
            self.organization_id,
            visible_project_ids=None if self.access.is_organization_admin else visible_project_ids,
        )
        return DocumentCountsRead(
            total=total, organization=organization, projects=projects, folders=folders
        )

    async def get(self, document_id: uuid.UUID) -> DocumentRead:
        return await self._read(await self._visible(document_id))

    async def list_versions(self, document_id: uuid.UUID) -> list[DocumentVersionRead]:
        document = await self._visible(document_id)
        versions = await self.repository.list_versions(document.document_id)
        users = await self.repository.get_user_refs(version.created_by for version in versions)
        return [version_read(version, users) for version in versions]

    async def download_link(
        self, document_id: uuid.UUID, document_version_id: uuid.UUID | None = None
    ) -> DownloadLink:
        document = await self._visible(document_id)
        version_id = document_version_id or document.current_version_id
        version = (
            await self.repository.get_version(version_id, document.document_id)
            if version_id
            else None
        )
        if version is None:
            raise DocumentVersionNotFound()
        expires_in = settings.storage_presign_ttl_seconds
        url = await self.storage.presigned_download_url(
            version.storage_key,
            filename=version.original_filename,
            content_type=version.mime_type,
            expires_in=expires_in,
        )
        return DownloadLink(url=url, expires_in=expires_in)

    # WRITES

    async def _check_folder(
        self, folder_id: uuid.UUID | None, project_id: uuid.UUID | None
    ) -> None:
        """The folder must be of the same container: the document's project, or the
        organization for organization documents."""
        if folder_id is None:
            return
        folder = await self.repository.get_folder(folder_id, self.organization_id)
        if folder is None or folder.project_id != project_id:
            raise InvalidFolder()

    async def create(self, data: DocumentCreate, upload: Upload) -> tuple[DocumentRead, str]:
        """Returns the document and the storage key of its file (to delete it if the
        commit fails)."""
        project_id = data.project_id
        if data.scope is DocumentScope.TASK:
            assert data.task_id is not None
            task_project_id = await self.repository.get_task_project(
                data.task_id, self.organization_id
            )
            if task_project_id is None or project_id not in (None, task_project_id):
                raise TaskNotFound()
            project_id = task_project_id
            if not await self.access.can_read(project_id):
                raise TaskNotFound()
        elif project_id is not None and not await self.access.can_read(project_id):
            raise ProjectNotFound()
        if not await self.access.can_write(project_id):
            raise NotAllowed()
        await self._check_folder(data.folder_id, project_id)

        inspected = await _inspect(upload)
        document = Document(
            document_id=uuid.uuid7(),
            organization_id=self.organization_id,
            scope=data.scope,
            project_id=project_id,
            task_id=data.task_id,
            folder_id=data.folder_id,
            title=data.title or PurePath(inspected.filename).stem[:MAX_TITLE_LENGTH] or "Document",
            description=data.description or None,
            created_by=self.user_id,
            updated_by=self.user_id,
        )
        self.db.add(document)
        await self.db.flush()
        version = await self._add_version(document, upload, inspected)
        return await self._read(document), version.storage_key

    async def add_version(self, document_id: uuid.UUID, upload: Upload) -> tuple[DocumentRead, str]:
        document = await self._visible(document_id, write=True, lock=True)
        inspected = await _inspect(upload)
        if document.current_version_id is not None:
            current = await self.repository.get_version(
                document.current_version_id, document.document_id
            )
            if current is not None and current.checksum_sha256 == inspected.checksum_sha256:
                raise UnchangedFile()
        version = await self._add_version(document, upload, inspected)
        return await self._read(document), version.storage_key

    async def _add_version(
        self, document: Document, upload: Upload, inspected: InspectedFile
    ) -> DocumentVersion:
        version_id = uuid.uuid7()
        key = document_version_key(self.organization_id, document.document_id, version_id)
        # Documents are indexed on upload only if the superadmin turned automatic indexing on
        # (Configuración); otherwise an admin does it from the Indexación screen. A new version
        # of a document that is already indexed or queued is always indexed: it replaces the
        # old text, or the index would keep serving it.
        index_now = (
            (await runtime_settings.refresh(self.db)).auto_indexing
            or document.indexed_version_id is not None
            or await self.repository.has_active_ingestion(document.document_id)
        )
        version = DocumentVersion(
            document_version_id=version_id,
            organization_id=self.organization_id,
            document_id=document.document_id,
            version_number=await self.repository.next_version_number(document.document_id),
            storage_key=key,
            original_filename=inspected.filename,
            mime_type=inspected.mime_type,
            size_bytes=inspected.size_bytes,
            checksum_sha256=inspected.checksum_sha256,
            status=(
                DocumentVersionStatus.PENDING if index_now else DocumentVersionStatus.NOT_INDEXED
            ),
            created_by=self.user_id,
        )
        self.db.add(version)
        await self.db.flush()

        document.current_version_id = version_id
        document.updated_by = self.user_id
        await self.repository.cancel_pending_ingestion(document.document_id)
        if index_now:
            self.db.add(
                IngestionJob(
                    organization_id=self.organization_id,
                    source_type=SourceType.DOCUMENT,
                    kind=IngestionJobKind.INGEST,
                    document_id=document.document_id,
                    document_version_id=version_id,
                    project_id=document.project_id,
                    task_id=document.task_id,
                    created_by=self.user_id,
                )
            )
        await self.db.flush()

        # Last: if it fails nothing is committed; if the commit fails afterwards, the
        # router deletes the object (or the orphan collector does)
        await self.storage.put(key, upload.file, content_type=inspected.mime_type)
        return version

    async def update(self, document_id: uuid.UUID, data: DocumentUpdate) -> DocumentRead:
        document = await self._visible(document_id, write=True)
        fields = data.model_fields_set
        text_before = (document.title, document.description)
        if "title" in fields and data.title is not None:
            document.title = data.title
        if "description" in fields:
            document.description = data.description or None
        if "folder_id" in fields:
            if data.folder_id is not None and document.scope is DocumentScope.TASK:
                raise InvalidFolder()
            await self._check_folder(data.folder_id, document.project_id)
            document.folder_id = data.folder_id
        document.updated_by = self.user_id
        if (document.title, document.description) != text_before:
            await self._reindex_text(document)
        await self.db.flush()
        return await self._read(document)

    async def _reindex_text(self, document: Document) -> None:
        """The title and the description are part of what is indexed (the header of every
        chunk, and the description chunk): a document that is in the index is processed
        again. One that is not (or is queued already: the job reads the new text) is left."""
        if (
            document.indexed_version_id is None
            or document.current_version_id is None
            or await self.repository.has_active_ingestion(document.document_id)
        ):
            return
        await self.repository.mark_version_pending(document.current_version_id)
        self.db.add(
            IngestionJob(
                organization_id=self.organization_id,
                source_type=SourceType.DOCUMENT,
                kind=IngestionJobKind.INGEST,
                document_id=document.document_id,
                document_version_id=document.current_version_id,
                project_id=document.project_id,
                task_id=document.task_id,
                created_by=self.user_id,
            )
        )

    async def delete(self, document_id: uuid.UUID) -> list[str]:
        """Deletes the document with its versions, chunks, embeddings and jobs.
        Returns the storage keys of its files, to delete after the commit."""
        document = await self._visible(document_id, write=True)
        keys = await self.repository.storage_keys(document.document_id)
        await self.repository.delete(document)
        return keys


class FolderService:
    def __init__(self, db: AsyncSession, tenant: TenantContext):
        self.db = db
        self.tenant = tenant
        self.repository = DocumentRepository(db)
        self.access = ContentAccess(db, tenant)

    async def _visible(self, folder_id: uuid.UUID, *, write: bool = False) -> Folder:
        folder = await self.repository.get_folder(folder_id, self.tenant.organization_id)
        if folder is None or not await self.access.can_read(folder.project_id):
            raise FolderNotFound()
        if write and not await self.access.can_write(folder.project_id):
            raise NotAllowed()
        return folder

    async def list(self, project_id: uuid.UUID | None) -> list[FolderRead]:
        if not await self.access.can_read(project_id):
            raise ProjectNotFound()
        folders = await self.repository.list_folders(self.tenant.organization_id, project_id)
        return [folder_read(folder) for folder in folders]

    async def _check_parent(
        self, parent_id: uuid.UUID | None, project_id: uuid.UUID | None
    ) -> None:
        if parent_id is None:
            return
        parent = await self.repository.get_folder(parent_id, self.tenant.organization_id)
        if parent is None or parent.project_id != project_id:
            raise FolderNotFound()

    async def _save(self, folder: Folder) -> None:
        try:
            # Savepoint: a duplicate name must not invalidate the caller's transaction
            async with self.db.begin_nested():
                self.db.add(folder)
                await self.db.flush()
        except IntegrityError as exc:
            if "uq_folders_parent_name" in str(exc.orig):
                raise FolderNameAlreadyExists() from exc
            raise

    async def create(self, data: FolderCreate) -> FolderRead:
        if not await self.access.can_read(data.project_id):
            raise ProjectNotFound()
        if not await self.access.can_write(data.project_id):
            raise NotAllowed()
        await self._check_parent(data.parent_id, data.project_id)
        folder = Folder(
            organization_id=self.tenant.organization_id,
            project_id=data.project_id,
            parent_id=data.parent_id,
            name=data.name,
            created_by=self.tenant.user.user_id,
            updated_by=self.tenant.user.user_id,
        )
        await self._save(folder)
        await self.db.refresh(folder)
        return folder_read(folder)

    async def update(self, folder_id: uuid.UUID, data: FolderUpdate) -> FolderRead:
        folder = await self._visible(folder_id, write=True)
        fields = data.model_fields_set
        if "name" in fields and data.name is not None:
            folder.name = data.name
        if "parent_id" in fields and data.parent_id != folder.parent_id:
            await self._check_parent(data.parent_id, folder.project_id)
            if (
                data.parent_id is not None
                and folder.folder_id in await self.repository.ancestor_ids(data.parent_id)
            ):
                raise FolderCycle()
            folder.parent_id = data.parent_id
        folder.updated_by = self.tenant.user.user_id
        await self._save(folder)
        await self.db.refresh(folder)
        return folder_read(folder)

    async def delete(self, folder_id: uuid.UUID) -> None:
        """Only empty folders (no subfolders nor documents)."""
        folder = await self._visible(folder_id, write=True)
        if await self.repository.folder_has_content(folder.folder_id):
            raise FolderNotEmpty()
        await self.repository.delete_folder(folder)
