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
    - subtask: a step of a task. Always belongs to a task.
    """

    EPIC = "epic"
    TASK = "task"
    SUBTASK = "subtask"


# Type that the parent of each type must have (None: no parent allowed)
PARENT_TYPE: dict[TaskType, TaskType | None] = {
    TaskType.EPIC: None,
    TaskType.TASK: TaskType.EPIC,
    TaskType.SUBTASK: TaskType.TASK,
}


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"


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
    """A work item of a project: an epic, a task or a subtask.

    Identified to users as ``<project key>-<number>`` (ATH-12). The number is unique
    in the project, immutable and never reused.

    Composite FKs keep everything inside the same project (and organization):
    - the project: deleting it removes its tasks;
    - the parent (same project): deleting a task removes its subtasks. Deleting an
      epic unlinks its tasks first (``TaskService.delete_task``), it does not delete them;
    - the assignee must be a member of the project: removing them from the project
      (or from the organization) unassigns their tasks.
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
        # Target of the composite FK from the subtasks/tasks of this task
        UniqueConstraint("task_id", "project_id", name="uq_tasks_task_project"),
        UniqueConstraint("project_id", "number", name="uq_tasks_project_number"),
        CheckConstraint("number > 0", name="ck_tasks_number"),
        # The parent's type (epic for tasks, task for subtasks) is checked by the service:
        # the type of a task never changes, so it cannot drift afterwards
        CheckConstraint(
            "(type = 'epic' AND parent_id IS NULL)"
            " OR type = 'task'"
            " OR (type = 'subtask' AND parent_id IS NOT NULL)",
            name="ck_tasks_parent",
        ),
        CheckConstraint("parent_id <> task_id", name="ck_tasks_not_own_parent"),
        # Children of a task/epic, and the cascade when deleting it
        Index("ix_core_tasks_parent_id", "parent_id"),
        # Tasks of an assignee, and the SET NULL from project_members
        Index("ix_core_tasks_project_assignee", "project_id", "assignee_id"),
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
    status: Mapped[TaskStatus] = mapped_column(
        _string_enum(TaskStatus, "ck_tasks_status"),
        nullable=False,
        server_default=TaskStatus.TODO.value,
    )
    priority: Mapped[TaskPriority] = mapped_column(
        _string_enum(TaskPriority, "ck_tasks_priority"),
        nullable=False,
        server_default=TaskPriority.MEDIUM.value,
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    due_date: Mapped[datetime.date | None] = mapped_column(Date)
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
