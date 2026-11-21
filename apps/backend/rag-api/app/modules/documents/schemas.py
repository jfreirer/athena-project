import datetime
import uuid
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, StringConstraints, field_validator, model_validator

from .models import (
    MAX_FOLDER_NAME_LENGTH,
    MAX_TITLE_LENGTH,
    DocumentScope,
    DocumentVersionStatus,
)

MAX_DESCRIPTION_LENGTH = 5000

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE_LENGTH)
]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=MAX_DESCRIPTION_LENGTH)
]
FolderName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_FOLDER_NAME_LENGTH)
]


class UserRefRead(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str | None


class DocumentVersionRead(BaseModel):
    document_version_id: uuid.UUID
    version_number: int
    original_filename: str
    # Detected from the content
    mime_type: str
    size_bytes: int
    checksum_sha256: str
    # pending | processing | indexed | failed
    status: DocumentVersionStatus
    indexed_at: datetime.datetime | None
    created_by: UserRefRead | None
    created_at: datetime.datetime


class DocumentRead(BaseModel):
    document_id: uuid.UUID
    scope: DocumentScope
    project_id: uuid.UUID | None
    task_id: uuid.UUID | None
    # Codes of where it lives ("ATH", "ATH-12"): none for what is not in a project (or task)
    project_key: str | None
    task_identifier: str | None
    folder_id: uuid.UUID | None
    title: str
    description: str | None
    # Latest uploaded version
    current_version: DocumentVersionRead | None
    # Version used by searches (null: not indexed yet)
    indexed_version_id: uuid.UUID | None
    # Kept out of the index by an admin (itself, or its task or project): never indexed
    excluded: bool
    created_by: UserRefRead | None
    updated_by: UserRefRead | None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class DocumentStatsRead(BaseModel):
    """Figures of the documents the user can see (optionally of one scope or project)."""

    documents: int
    folders: int
    # Latest version of every document
    size_bytes: int
    # Versions kept in the history, the latest ones included
    versions: int
    # By processing status of the latest version
    indexed: int
    not_indexed: int
    in_progress: int
    failed: int
    # Kept out of the index by an admin (itself, its task or its project)
    excluded: int
    # Uploaded in the last ``recent_days`` days
    recent: int
    recent_days: int
    last_updated_at: datetime.datetime | None


class DocumentCountsRead(BaseModel):
    """How many documents the user sees, to label the nodes of the tree of the page."""

    total: int
    # Of the organization (neither project nor task)
    organization: int
    # By project, the documents of its tasks included
    projects: dict[uuid.UUID, int]
    # By folder, only what is directly in it
    folders: dict[uuid.UUID, int]


class DocumentCreate(BaseModel):
    """Fields of the form that uploads a new document (with its file).

    - organization: neither ``project_id`` nor ``task_id``.
    - project: ``project_id``.
    - task: ``task_id`` (its project is taken from the task); never in a folder.

    ``title``: by default, the file name without extension.
    """

    scope: DocumentScope
    project_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None
    folder_id: uuid.UUID | None = None
    title: Title | None = None
    description: Description | None = None

    @model_validator(mode="after")
    def check_scope(self) -> "DocumentCreate":
        if self.scope is DocumentScope.ORGANIZATION and (self.project_id or self.task_id):
            raise ValueError("An organization document has no project nor task")
        if self.scope is DocumentScope.PROJECT and (not self.project_id or self.task_id):
            raise ValueError("A project document needs project_id (and no task_id)")
        if self.scope is DocumentScope.TASK:
            if not self.task_id:
                raise ValueError("A task document needs task_id")
            if self.folder_id:
                raise ValueError("Task documents cannot be in folders")
        return self


class DocumentUpdate(BaseModel):
    """Partial update: only the fields sent change. ``description: null`` clears it;
    ``folder_id: null`` moves the document out of its folder. The scope is fixed."""

    title: Title | None = None
    description: Description | None = None
    folder_id: uuid.UUID | None = None

    @field_validator("title")
    @classmethod
    def title_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("title cannot be null")
        return value


class DocumentSort(StrEnum):
    TITLE = "title"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"


class DownloadLink(BaseModel):
    url: str
    expires_in: int


class FolderRead(BaseModel):
    folder_id: uuid.UUID
    # Null: a folder of the organization
    project_id: uuid.UUID | None
    # Null: a top-level folder
    parent_id: uuid.UUID | None
    name: str
    created_at: datetime.datetime
    updated_at: datetime.datetime


class FolderCreate(BaseModel):
    name: FolderName
    project_id: uuid.UUID | None = None
    parent_id: uuid.UUID | None = None


class FolderUpdate(BaseModel):
    """Rename and/or move (``parent_id: null`` moves it to the top level). A folder
    never changes of project."""

    name: FolderName | None = None
    parent_id: uuid.UUID | None = None

    @field_validator("name")
    @classmethod
    def name_not_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("name cannot be null")
        return value
