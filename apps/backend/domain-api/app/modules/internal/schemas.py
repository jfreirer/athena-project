import datetime
import uuid

from pydantic import BaseModel, Field

from app.modules.tasks.models import BugResolution, BugSeverity, TaskType
from app.modules.workflows.statuses import StatusCategory

# Max ids per internal request
MAX_IDS = 500


class TaskEffortRequest(BaseModel):
    """Effort of work items, only within this organization and these projects (the
    ones rag-api already authorized for the user)."""

    organization_id: uuid.UUID
    project_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)
    task_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)


class TaskEffort(BaseModel):
    task_id: uuid.UUID
    project_id: uuid.UUID
    project_key: str
    project_name: str
    # ATH-12
    key: str
    type: TaskType
    title: str
    status_category: StatusCategory
    estimate_minutes: int | None
    # Logged on the item and everything below it (subtasks)
    actual_minutes: int


class TaskEffortResponse(BaseModel):
    items: list[TaskEffort]


class FinishedEstimatesRequest(BaseModel):
    """The finished tasks and bugs of a project that have an estimate, most recently
    updated first (the estimate review of rag-api)."""

    organization_id: uuid.UUID
    project_id: uuid.UUID
    limit: int = Field(ge=1, le=MAX_IDS)


class TaskAssigneesRequest(BaseModel):
    """Assignees of work items, only within this organization and these projects (the
    ones rag-api already authorized for the user). ``project_id``: the project the item
    is being created in; it tells whether each assignee is one of its members."""

    organization_id: uuid.UUID
    project_id: uuid.UUID
    project_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)
    task_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)


class TaskAssignee(BaseModel):
    task_id: uuid.UUID
    # ATH-12
    key: str
    title: str
    status_category: StatusCategory
    # Null: unassigned
    assignee_id: uuid.UUID | None
    assignee_name: str | None
    # Member of the requested project (not necessarily of the item's project)
    assignee_is_member: bool


class TaskAssigneesResponse(BaseModel):
    items: list[TaskAssignee]


# BUGS (resolution proposals of rag-api)

# Characters kept of each long text sent to rag-api (it goes into an LLM prompt)
MAX_TEXT_CHARS = 2000
MAX_COMMENTS = 10


class CommentSnapshot(BaseModel):
    author: str
    body: str
    created_at: datetime.datetime


class BugSnapshotRequest(BaseModel):
    organization_id: uuid.UUID
    project_id: uuid.UUID
    number: int = Field(ge=1)
    max_comments: int = Field(default=5, ge=0, le=MAX_COMMENTS)


class BugSnapshot(BaseModel):
    """A work item as it is now (rag-api checks it is an unresolved bug)."""

    task_id: uuid.UUID
    key: str
    type: TaskType
    status_category: StatusCategory
    title: str
    description: str | None
    severity: BugSeverity | None
    steps_to_reproduce: str | None
    environment: str | None
    affected_version: str | None
    # Most recent comments, oldest first
    comments: list[CommentSnapshot]


class ResolutionContextRequest(BaseModel):
    organization_id: uuid.UUID
    project_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)
    task_ids: list[uuid.UUID] = Field(max_length=MAX_IDS)
    max_comments: int = Field(default=5, ge=0, le=MAX_COMMENTS)


class ResolvedBug(BaseModel):
    """A resolved bug usable as a reference: finished, and fixed or with an
    undocumented resolution."""

    task_id: uuid.UUID
    project_id: uuid.UUID
    project_name: str
    key: str
    title: str
    description: str | None
    steps_to_reproduce: str | None
    environment: str | None
    resolution: BugResolution | None
    root_cause: str | None
    resolution_summary: str | None
    fixed_in_version: str | None
    # When it was last moved to a finished status (null: unknown)
    closed_at: datetime.datetime | None
    subtasks: list[str]
    comments: list[CommentSnapshot]


class ResolutionContextResponse(BaseModel):
    items: list[ResolvedBug]


# PROJECTS (project planning of rag-api)

# Work items read per project (most recent first beyond this)
MAX_ITEMS_PER_PROJECT = 300


class ProjectStructureRequest(BaseModel):
    organization_id: uuid.UUID
    project_ids: list[uuid.UUID] = Field(max_length=20)


class StructureItem(BaseModel):
    task_id: uuid.UUID
    key: str
    type: TaskType
    title: str
    description: str | None
    status_category: StatusCategory
    estimate_minutes: int | None
    # Logged on the item and everything below it
    actual_minutes: int


class StructureEpic(StructureItem):
    tasks: list[StructureItem]


class ProjectStructure(BaseModel):
    project_id: uuid.UUID
    key: str
    name: str
    description: str | None
    # Tasks and bugs (not epics nor subtasks)
    task_count: int
    estimate_minutes: int
    actual_minutes: int
    epics: list[StructureEpic]
    # Tasks and bugs outside any epic
    tasks_without_epic: list[StructureItem]


class ProjectStructureResponse(BaseModel):
    projects: list[ProjectStructure]
