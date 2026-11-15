import datetime
import uuid
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Date,
    Enum,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin, audit_user_column


class TaskType(StrEnum):
    """Kind of work item. All of them share the project's numbering (ATH-1, ATH-2...).

    Hierarchy (see ck_tasks_parent and ``TaskService``):
    - epic: a large body of work. Never has a parent.
    - task: a unit of work. Optionally belongs to an epic.
    - bug: a defect. Like a task (optionally in an epic, may have subtasks), plus
      its BugDetails.
    - subtask: a step of a task or a bug. Always has a parent.
    """

    EPIC = "epic"
    TASK = "task"
    BUG = "bug"
    SUBTASK = "subtask"


# Types the parent of each type may have (empty: no parent allowed)
PARENT_TYPES: dict[TaskType, tuple[TaskType, ...]] = {
    TaskType.EPIC: (),
    TaskType.TASK: (TaskType.EPIC,),
    TaskType.BUG: (TaskType.EPIC,),
    TaskType.SUBTASK: (TaskType.TASK, TaskType.BUG),
}


class BugSeverity(StrEnum):
    """Impact of a bug (how bad it is), independent of its priority (how soon to fix it)."""

    BLOCKER = "blocker"
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    TRIVIAL = "trivial"


class BugResolution(StrEnum):
    """How a bug was closed. Only ``fixed`` bugs are references for the resolution
    proposals of rag-api (docs/rag/bug-resolution-plan.md)."""

    FIXED = "fixed"
    DUPLICATE = "duplicate"
    CANNOT_REPRODUCE = "cannot_reproduce"
    WONT_FIX = "wont_fix"
    WORKS_AS_DESIGNED = "works_as_designed"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


def _string_enum(enum: type[StrEnum], constraint: str) -> Enum:
    """Stored as VARCHAR + CHECK (not a native PG enum) so adding values is a trivial migration."""
    return Enum(
        enum,
        name=constraint,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda values: [value.value for value in values],
    )


class Task(OrganizationScopedMixin, Base):
    """A work item of a project: an epic, a task, a bug or a subtask.

    Identified to users as ``<project key>-<number>`` (ATH-12). The number is unique
    in the project, immutable and never reused.

    Composite FKs keep everything inside the same project (and organization):
    - the project: deleting it removes its tasks;
    - the parent (same project): deleting a task removes its subtasks. Deleting an
      epic unlinks its tasks first (``TaskService.delete_task``), it does not delete them;
    - the assignee must be a member of the project: removing them from the project
      (or from the organization) unassigns their tasks;
    - the status is one of the project's workflow: a status in use cannot be deleted
      (NO ACTION, checked at the end of the statement, so deleting the whole project
      still cascades to both tasks and statuses).
    """

    __tablename__ = "tasks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_tasks_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["parent_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_tasks_parent_project",
            ondelete="CASCADE",
        ),
        # SET NULL (assignee_id): only the assignee is cleared, project_id stays
        ForeignKeyConstraint(
            ["project_id", "assignee_id"],
            ["core.project_members.project_id", "core.project_members.user_id"],
            name="fk_tasks_assignee_project_member",
            ondelete="SET NULL (assignee_id)",
        ),
        ForeignKeyConstraint(
            ["status_id", "project_id"],
            ["core.workflow_statuses.status_id", "core.workflow_statuses.project_id"],
            name="fk_tasks_status_project",
        ),
        # Target of the composite FK from the subtasks/tasks of this task
        UniqueConstraint("task_id", "project_id", name="uq_tasks_task_project"),
        # Target of the FK from bug_details: only bugs have them (type is immutable)
        UniqueConstraint(
            "task_id", "type", "organization_id", name="uq_tasks_task_type_organization"
        ),
        UniqueConstraint("project_id", "number", name="uq_tasks_project_number"),
        CheckConstraint("number > 0", name="ck_tasks_number"),
        # The parent's type (epic for tasks, task for subtasks) is checked by the service:
        # the type of a task never changes, so it cannot drift afterwards
        CheckConstraint(
            "(type = 'epic' AND parent_id IS NULL)"
            " OR type IN ('task', 'bug')"
            " OR (type = 'subtask' AND parent_id IS NOT NULL)",
            name="ck_tasks_parent",
        ),
        CheckConstraint("parent_id <> task_id", name="ck_tasks_not_own_parent"),
        # Only tasks and bugs are estimated: an epic adds up its children, a subtask
        # counts in its parent's estimate
        CheckConstraint(
            "estimate_minutes IS NULL OR (estimate_minutes > 0 AND type IN ('task', 'bug'))",
            name="ck_tasks_estimate",
        ),
        # Children of a task/epic, and the cascade when deleting it
        Index("ix_core_tasks_parent_id", "parent_id"),
        # Tasks of an assignee, and the SET NULL from project_members
        Index("ix_core_tasks_project_assignee", "project_id", "assignee_id"),
        # Board columns, and the check when deleting a status
        Index("ix_core_tasks_status_id", "status_id"),
        {"schema": "core"},
    )

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("uuidv7()"),
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Taken from Project.task_counter. Immutable
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    # Immutable: the hierarchy rules depend on it
    type: Mapped[TaskType] = mapped_column(_string_enum(TaskType, "ck_tasks_type"), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Stored stripped
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    # Plain text for now. Length limited by the API (TaskDescription)
    description: Mapped[str | None] = mapped_column(Text)
    # A status of the project's workflow. Changes follow its transitions
    status_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    priority: Mapped[TaskPriority] = mapped_column(
        _string_enum(TaskPriority, "ck_tasks_priority"),
        nullable=False,
        server_default=TaskPriority.MEDIUM.value,
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    due_date: Mapped[datetime.date | None] = mapped_column(Date)
    # Initial estimate of the work, in minutes (tasks and bugs only)
    estimate_minutes: Mapped[int | None] = mapped_column(Integer)
    # Audit: created_by is the reporter; updated_by the last editor
    created_by: Mapped[uuid.UUID | None] = audit_user_column("fk_tasks_created_by")
    updated_by: Mapped[uuid.UUID | None] = audit_user_column("fk_tasks_updated_by")
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )


class BugDetails(OrganizationScopedMixin, Base):
    """Data specific to bugs, 1:1 with their task (only for tasks of type bug).

    The FK includes the task type with a column that can only be 'bug', so the
    database rejects details for any other type. Deleting the bug deletes them.
    """

    __tablename__ = "bug_details"
    __table_args__ = (
        ForeignKeyConstraint(
            ["task_id", "task_type", "organization_id"],
            ["core.tasks.task_id", "core.tasks.type", "core.tasks.organization_id"],
            name="fk_bug_details_task",
            ondelete="CASCADE",
        ),
        CheckConstraint("task_type = 'bug'", name="ck_bug_details_task_type"),
        {"schema": "core"},
    )

    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    # Always 'bug': part of the FK so only bugs can have details
    task_type: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=TaskType.BUG.value
    )
    # organization_id comes from OrganizationScopedMixin
    severity: Mapped[BugSeverity] = mapped_column(
        _string_enum(BugSeverity, "ck_bug_details_severity"), nullable=False
    )
    steps_to_reproduce: Mapped[str | None] = mapped_column(Text)
    # Where it happens: browser, OS, device, deployment (production, staging...)
    environment: Mapped[str | None] = mapped_column(String(255))
    affected_version: Mapped[str | None] = mapped_column(String(50))
    # How it was resolved (optional, usually filled in when it is closed). Null: not
    # documented
    resolution: Mapped[BugResolution | None] = mapped_column(
        _string_enum(BugResolution, "ck_bug_details_resolution")
    )
    # Root cause found
    root_cause: Mapped[str | None] = mapped_column(Text)
    # What was done to resolve it
    resolution_summary: Mapped[str | None] = mapped_column(Text)
    # Version where it was fixed (counterpart of affected_version)
    fixed_in_version: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
