"""Documents and folders.

Permissions (see app/modules/auth/access.py):
- organization content: any member reads; organization admins write.
- project and task content: any project role reads; project members and admins
  (and organization admins) write.
Content the user cannot see answers 404 (no enumeration); content the user can see
but not change answers 403.
"""

import logging
import uuid
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import RedirectResponse
from pydantic import ValidationError

from app.core.dependencies import DBSession
from app.core.listing import SearchTerm, Sorting, sorting_params
from app.core.pagination import Page, Pagination
from app.core.storage import Storage, StorageBackend
from app.modules.auth.dependencies import AccessibleProjectIds, CurrentTenant

from . import exceptions as errors
from .files import EmptyFile, FileTooLarge, UnsupportedFileType
from .models import DocumentScope
from .schemas import (
    DocumentCreate,
    DocumentCountsRead,
    DocumentRead,
    DocumentSort,
    DocumentStatsRead,
    DocumentUpdate,
    DocumentVersionRead,
    DownloadLink,
    FolderCreate,
    FolderRead,
    FolderUpdate,
)
from .service import DocumentService, FolderService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Documents"])

# Exception -> (status, detail)
ERRORS: dict[type[Exception], tuple[int, str]] = {
    errors.DocumentNotFound: (status.HTTP_404_NOT_FOUND, "Document not found"),
    errors.DocumentVersionNotFound: (status.HTTP_404_NOT_FOUND, "Document version not found"),
    errors.FolderNotFound: (status.HTTP_404_NOT_FOUND, "Folder not found"),
    errors.ProjectNotFound: (status.HTTP_404_NOT_FOUND, "Project not found"),
    errors.TaskNotFound: (status.HTTP_404_NOT_FOUND, "Task not found"),
    errors.NotAllowed: (status.HTTP_403_FORBIDDEN, "Not allowed to change this content"),
    errors.InvalidFolder: (
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "The folder must be of the same project as the document (task documents have no folder)",
    ),
    errors.FolderNameAlreadyExists: (
        status.HTTP_409_CONFLICT,
        "A folder with this name already exists here",
    ),
    errors.FolderNotEmpty: (status.HTTP_409_CONFLICT, "The folder is not empty"),
    errors.FolderCycle: (
        status.HTTP_409_CONFLICT,
        "A folder cannot be moved into itself or into one of its subfolders",
    ),
    errors.UnchangedFile: (status.HTTP_409_CONFLICT, "The file has not changed"),
    FileTooLarge: (status.HTTP_413_CONTENT_TOO_LARGE, "The file is too large"),
    EmptyFile: (status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is empty"),
    UnsupportedFileType: (
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        "Unsupported file type (or the extension does not match the content)",
    ),
}
HANDLED = tuple(ERRORS)


def http_error(exc: Exception) -> HTTPException:
    status_code, detail = ERRORS[type(exc)]
    return HTTPException(status_code=status_code, detail=detail)


async def delete_objects(storage: StorageBackend, keys: list[str]) -> None:
    """Best effort: an object that cannot be deleted is left to the orphan collector."""
    for key in keys:
        try:
            await storage.delete(key)
        except Exception:
            logger.warning("Could not delete object %s; the orphan collector will", key)


async def commit_upload(db, storage: StorageBackend, read: DocumentRead, key: str) -> DocumentRead:
    """Commit an upload; if the commit fails, its file must not stay in the storage."""
    try:
        await db.commit()
    except Exception:
        await delete_objects(storage, [key])
        raise
    return read


# DOCUMENTS


def document_create_form(
    scope: Annotated[DocumentScope, Form()],
    project_id: Annotated[uuid.UUID | None, Form()] = None,
    task_id: Annotated[uuid.UUID | None, Form()] = None,
    folder_id: Annotated[uuid.UUID | None, Form()] = None,
    title: Annotated[str | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
) -> DocumentCreate:
    """The form fields that come with the file (multipart), validated as DocumentCreate."""
    try:
        return DocumentCreate(
            scope=scope,
            project_id=project_id,
            task_id=task_id,
            folder_id=folder_id,
            title=title,
            description=description,
        )
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("body", *error["loc"])} for error in exc.errors(include_url=False)]
        )


@router.get("/documents", response_model=Page[DocumentRead])
async def list_documents(
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
    visible_project_ids: AccessibleProjectIds,
    pagination: Pagination,
    sorting: Annotated[
        Sorting[DocumentSort],
        Depends(sorting_params(DocumentSort, DocumentSort.TITLE)),
    ],
    search: SearchTerm = None,
    scope: Annotated[
        list[DocumentScope] | None,
        Query(description="Only these scopes (repeatable: scope=project&scope=task)"),
    ] = None,
    project_id: uuid.UUID | None = None,
    task_id: uuid.UUID | None = None,
    folder_id: uuid.UUID | None = None,
    root_only: Annotated[
        bool, Query(description="Only documents outside folders (ignored with folder_id)")
    ] = False,
    subfolders: Annotated[
        bool, Query(description="With folder_id: also the documents of the folders below it")
    ] = False,
):
    """Documents the user can see: of the organization and of the projects where
    the user has a role (all of them for organization admins)."""
    items, total = await DocumentService(db, storage, tenant).list(
        sorting=sorting,
        limit=pagination.limit,
        offset=pagination.offset,
        visible_project_ids=visible_project_ids,
        scope=scope,
        project_id=project_id,
        task_id=task_id,
        folder_id=folder_id,
        root_only=root_only,
        subfolders=subfolders,
        search=search,
    )
    return Page.build(items, total, pagination)


@router.get("/documents/stats", response_model=DocumentStatsRead)
async def document_stats(
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
    visible_project_ids: AccessibleProjectIds,
    scope: Annotated[list[DocumentScope] | None, Query()] = None,
    project_id: uuid.UUID | None = None,
    folder_id: uuid.UUID | None = None,
    root_only: bool = False,
    subfolders: bool = False,
):
    """Figures of the documents the user can see: how many, their size, how many are
    searchable, still being processed, failed or excluded. Declared before
    ``/documents/{document_id}``, which would take "stats" for an id."""
    return await DocumentService(db, storage, tenant).stats(
        visible_project_ids=visible_project_ids,
        scope=scope,
        project_id=project_id,
        folder_id=folder_id,
        root_only=root_only,
        subfolders=subfolders,
    )


@router.get("/documents/counts", response_model=DocumentCountsRead)
async def document_counts(
    tenant: CurrentTenant, db: DBSession, storage: Storage, visible_project_ids: AccessibleProjectIds
):
    """How many documents the user sees: in all, of the organization, by project and by
    folder (what is directly in it). Declared before ``/documents/{document_id}``."""
    return await DocumentService(db, storage, tenant).counts(visible_project_ids=visible_project_ids)


@router.post("/documents", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def create_document(
    data: Annotated[DocumentCreate, Depends(document_create_form)],
    file: Annotated[UploadFile, File(description="The file of the first version")],
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
):
    """Uploads a document with its first version. Its processing (extraction,
    chunks and embeddings) is queued: the version starts as ``pending``."""
    try:
        read, key = await DocumentService(db, storage, tenant).create(data, file)
    except HANDLED as exc:
        raise http_error(exc)
    return await commit_upload(db, storage, read, key)


@router.get("/documents/{document_id}", response_model=DocumentRead)
async def get_document(
    document_id: uuid.UUID, tenant: CurrentTenant, db: DBSession, storage: Storage
):
    try:
        return await DocumentService(db, storage, tenant).get(document_id)
    except HANDLED as exc:
        raise http_error(exc)


@router.patch("/documents/{document_id}", response_model=DocumentRead)
async def update_document(
    document_id: uuid.UUID,
    data: DocumentUpdate,
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
):
    try:
        read = await DocumentService(db, storage, tenant).update(document_id, data)
    except HANDLED as exc:
        raise http_error(exc)
    await db.commit()
    return read


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID, tenant: CurrentTenant, db: DBSession, storage: Storage
) -> None:
    """Deletes the document, all its versions and their files, and removes it from
    the search index."""
    try:
        keys = await DocumentService(db, storage, tenant).delete(document_id)
    except HANDLED as exc:
        raise http_error(exc)
    await db.commit()
    await delete_objects(storage, keys)


# VERSIONS


@router.get("/documents/{document_id}/versions", response_model=list[DocumentVersionRead])
async def list_versions(
    document_id: uuid.UUID, tenant: CurrentTenant, db: DBSession, storage: Storage
):
    """All the versions of the document, newest first."""
    try:
        return await DocumentService(db, storage, tenant).list_versions(document_id)
    except HANDLED as exc:
        raise http_error(exc)


@router.post(
    "/documents/{document_id}/versions",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_version(
    document_id: uuid.UUID,
    file: Annotated[UploadFile, File()],
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
):
    """Uploads a new version, which becomes the current one. Searches keep using the
    indexed version until the new one is processed."""
    try:
        read, key = await DocumentService(db, storage, tenant).add_version(document_id, file)
    except HANDLED as exc:
        raise http_error(exc)
    return await commit_upload(db, storage, read, key)


# DOWNLOADS


def download_response(link: DownloadLink, redirect: bool):
    if redirect:
        return RedirectResponse(link.url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    return link


RedirectParam = Annotated[
    bool,
    Query(description="Redirect to the file (true) or return the temporary link as JSON"),
]


@router.get(
    "/documents/{document_id}/download",
    response_model=DownloadLink,
    responses={307: {"description": "Redirect to a temporary link to the file"}},
)
async def download_document(
    document_id: uuid.UUID,
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
    redirect: RedirectParam = True,
):
    """The file of the current version, through a temporary link."""
    try:
        link = await DocumentService(db, storage, tenant).download_link(document_id)
    except HANDLED as exc:
        raise http_error(exc)
    return download_response(link, redirect)


@router.get(
    "/documents/{document_id}/versions/{document_version_id}/download",
    response_model=DownloadLink,
    responses={307: {"description": "Redirect to a temporary link to the file"}},
)
async def download_version(
    document_id: uuid.UUID,
    document_version_id: uuid.UUID,
    tenant: CurrentTenant,
    db: DBSession,
    storage: Storage,
    redirect: RedirectParam = True,
):
    try:
        link = await DocumentService(db, storage, tenant).download_link(
            document_id, document_version_id
        )
    except HANDLED as exc:
        raise http_error(exc)
    return download_response(link, redirect)


# FOLDERS


@router.get("/folders", response_model=list[FolderRead])
async def list_folders(
    tenant: CurrentTenant,
    db: DBSession,
    project_id: Annotated[
        uuid.UUID | None,
        Query(description="Folders of this project; without it, of the organization"),
    ] = None,
):
    """All the folders of the organization or of a project (flat: build the tree
    with ``parent_id``)."""
    try:
        return await FolderService(db, tenant).list(project_id)
    except HANDLED as exc:
        raise http_error(exc)


@router.post("/folders", response_model=FolderRead, status_code=status.HTTP_201_CREATED)
async def create_folder(data: FolderCreate, tenant: CurrentTenant, db: DBSession):
    try:
        folder = await FolderService(db, tenant).create(data)
    except HANDLED as exc:
        raise http_error(exc)
    await db.commit()
    return folder


@router.patch("/folders/{folder_id}", response_model=FolderRead)
async def update_folder(
    folder_id: uuid.UUID, data: FolderUpdate, tenant: CurrentTenant, db: DBSession
):
    try:
        folder = await FolderService(db, tenant).update(folder_id, data)
    except HANDLED as exc:
        raise http_error(exc)
    await db.commit()
    return folder


@router.delete("/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(folder_id: uuid.UUID, tenant: CurrentTenant, db: DBSession) -> None:
    """Only empty folders: move or delete their documents and subfolders first."""
    try:
        await FolderService(db, tenant).delete(folder_id)
    except HANDLED as exc:
        raise http_error(exc)
    await db.commit()
