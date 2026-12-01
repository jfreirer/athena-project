import datetime
import uuid
from enum import StrEnum

from pydantic import BaseModel, Field

from .models import ExclusionScope, SourceType

# Most items one request can reindex (what a person can select by hand)
MAX_REINDEX_BATCH = 500


class ItemStatus(StrEnum):
    """Where an item of core (or a document) is with respect to the index."""

    INDEXED = "indexed"
    # A job is queued or running
    PENDING = "pending"
    FAILED = "failed"
    # No chunks and no job: the worker has not reached it yet
    NOT_INDEXED = "not_indexed"
    EXCLUDED = "excluded"


class IndexItemSort(StrEnum):
    """What the list of items can be sorted by. Without one, the most recently changed first."""

    TYPE = "type"
    TITLE = "title"
    # By project code, then by task code: what is of the organization (no code) goes last
    SCOPE = "scope"
    # Problems first: failed, queued, not indexed, indexed, excluded
    STATUS = "status"
    CHUNKS = "chunks"
    INDEXED_AT = "indexed_at"


class ExcludedBy(StrEnum):
    """Why an item is excluded: itself, or something that contains it."""

    SELF = "self"
    TASK = "task"
    PROJECT = "project"


class IndexItem(BaseModel):
    source_type: SourceType
    # Project, task, comment or document id (the task id for a task history)
    item_id: uuid.UUID
    title: str
    subtitle: str | None
    project_id: uuid.UUID | None
    # Codes of where it lives ("ATH", "ATH-12"): none for what is not in a project (or task)
    project_key: str | None
    task_identifier: str | None
    status: ItemStatus
    chunk_count: int
    indexed_at: datetime.datetime | None
    source_updated_at: datetime.datetime | None
    last_error: str | None
    excluded_by: ExcludedBy | None
    # What to send to exclude it (a task history is excluded by excluding its task)
    exclusion_scope: ExclusionScope


class TypeSummary(BaseModel):
    source_type: SourceType
    total: int
    indexed: int
    pending: int
    failed: int
    not_indexed: int
    excluded: int


class IndexOverview(BaseModel):
    types: list[TypeSummary]
    pending_jobs: int
    failed_jobs: int
    # Last time a worker finished a job: if it is old and there are pending jobs, the worker
    # is probably stopped
    last_job_finished_at: datetime.datetime | None


class ExclusionInput(BaseModel):
    scope: ExclusionScope
    source_id: uuid.UUID


class ReindexInput(BaseModel):
    source_type: SourceType
    item_id: uuid.UUID


class ReindexPendingInput(BaseModel):
    # None: every type
    source_type: SourceType | None = None


class QueuedResponse(BaseModel):
    queued: int


class ReindexBatchInput(BaseModel):
    items: list[ReindexInput] = Field(min_length=1, max_length=MAX_REINDEX_BATCH)


class ReindexBatchResponse(BaseModel):
    queued: int
    # Excluded, already queued or no longer existing: nothing was queued for them
    skipped: int
