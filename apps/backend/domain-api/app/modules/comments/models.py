import datetime
import uuid

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import OrganizationScopedMixin

MAX_COMMENT_LENGTH = 10_000


class Comment(OrganizationScopedMixin, Base):
    """A comment on a project (``task_id`` null) or on one of its work items (epic,
    task, bug or subtask). Plain text.

    Composite FKs keep it in the project of the task; deleting the task or the
    project deletes its comments. ``author_id`` points to the user (not to the project
    membership), so comments are kept when the author leaves the project.
    """

    __tablename__ = "comments"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_comments_project_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_comments_task_project",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["author_id"], ["core.users.user_id"], name="fk_comments_author", ondelete="RESTRICT"
        ),
        CheckConstraint(
            f"length(body) BETWEEN 1 AND {MAX_COMMENT_LENGTH}", name="ck_comments_body"
        ),
        # Target of composite FKs from other schemas (rag.chunks) that keep the
        # referencing row in the same organization as the comment
        UniqueConstraint("comment_id", "organization_id", name="uq_comments_comment_organization"),
        # Comments of a task, newest first (and the cascade when deleting it)
        Index("ix_core_comments_task_created", "task_id", "created_at"),
        # Comments of the project itself
        Index("ix_core_comments_project_created", "project_id", "created_at"),
        Index("ix_core_comments_author_id", "author_id"),
        {"schema": "core"},
    )

    comment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("uuidv7()")
    )
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Null: a comment on the project itself
    task_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    author_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Plain text, stored stripped
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
        onupdate=func.now(),
    )
    # When its text was last edited (null: never)
    edited_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
