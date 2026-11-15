"""Resolution proposals of an unresolved bug, generated from similar resolved bugs,
and their ratings (docs/rag/bug-resolution-plan.md).

They live only in rag: they are never published as comments of the bug nor indexed,
so they never end up as evidence for future proposals.
"""

import datetime
import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.models import (
    RAG_SCHEMA,
    OrganizationScopedMixin,
    created_at_column,
    string_enum,
    updated_at_column,
    uuid_pk,
)


class SuggestionStatus(StrEnum):
    PENDING = "pending"
    GENERATING = "generating"
    READY = "ready"
    # No similar resolved bugs: the LLM is not called
    NO_REFERENCES = "no_references"
    FAILED = "failed"


class SuggestionStage(StrEnum):
    SEARCHING = "searching"
    READING = "reading"
    DRAFTING = "drafting"


class Rating(StrEnum):
    USEFUL = "useful"
    NOT_USEFUL = "not_useful"


class BugResolutionSuggestion(OrganizationScopedMixin, Base):
    """One request of proposals for a bug, with the snapshot of the bug it was made
    for, the similar bugs found and the proposals. The table is also the queue of
    the worker. Deleting the bug deletes its suggestions."""

    __tablename__ = "bug_resolution_suggestions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["task_id", "project_id"],
            ["core.tasks.task_id", "core.tasks.project_id"],
            name="fk_bug_resolution_suggestions_task_project",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["requested_by"],
            ["core.users.user_id"],
            name="fk_bug_resolution_suggestions_requested_by",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "bug_resolution_suggestion_id",
            "organization_id",
            name="uq_bug_resolution_suggestions_suggestion_organization",
        ),
        CheckConstraint(
            "attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts",
            name="ck_bug_resolution_suggestions_attempts",
        ),
        CheckConstraint(
            "input_hash ~ '^[0-9a-f]{64}$'", name="ck_bug_resolution_suggestions_input_hash"
        ),
        # History of a bug, newest first
        Index("ix_rag_bug_resolution_suggestions_task_created", "task_id", "created_at"),
        # Cache: same bug and same input
        Index("ix_rag_bug_resolution_suggestions_task_input", "task_id", "input_hash"),
        Index(
            "ix_rag_bug_resolution_suggestions_pending_run_after",
            "run_after",
            postgresql_where=text("status = 'pending'"),
        ),
        # Limit of requests per user and hour
        Index(
            "ix_rag_bug_resolution_suggestions_requester_created",
            "organization_id",
            "requested_by",
            "created_at",
        ),
        {"schema": RAG_SCHEMA},
    )

    bug_resolution_suggestion_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # The bug when it was requested (title, description, steps, environment, comments)
    input_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    input_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    # Projects visible for the user when requested: references never come from others
    allowed_project_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False
    )
    status: Mapped[SuggestionStatus] = mapped_column(
        string_enum(SuggestionStatus, "ck_bug_resolution_suggestions_status"),
        nullable=False,
        server_default=SuggestionStatus.PENDING.value,
    )
    stage: Mapped[SuggestionStage | None] = mapped_column(
        string_enum(SuggestionStage, "ck_bug_resolution_suggestions_stage")
    )
    # Similar resolved bugs used as references
    similar_bugs: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    proposals: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    # Traceability
    llm_model: Mapped[str | None] = mapped_column(String(100))
    embedding_model: Mapped[str | None] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(20))
    input_tokens: Mapped[int | None] = mapped_column()
    output_tokens: Mapped[int | None] = mapped_column()
    # Queue
    attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default=text("0"))
    max_attempts: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("3")
    )
    run_after: Mapped[datetime.datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")
    )
    locked_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    locked_by: Mapped[str | None] = mapped_column(String(100))
    started_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    finished_at: Mapped[datetime.datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()


class BugResolutionFeedback(OrganizationScopedMixin, Base):
    """Rating of a suggestion by a user (one per user, can be changed)."""

    __tablename__ = "bug_resolution_feedback"
    __table_args__ = (
        ForeignKeyConstraint(
            ["bug_resolution_suggestion_id", "organization_id"],
            [
                "rag.bug_resolution_suggestions.bug_resolution_suggestion_id",
                "rag.bug_resolution_suggestions.organization_id",
            ],
            name="fk_bug_resolution_feedback_suggestion_organization",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["user_id"],
            ["core.users.user_id"],
            name="fk_bug_resolution_feedback_user",
            ondelete="CASCADE",
        ),
        UniqueConstraint(
            "bug_resolution_suggestion_id",
            "user_id",
            name="uq_bug_resolution_feedback_suggestion_user",
        ),
        CheckConstraint(
            "proposal_index IS NULL OR proposal_index >= 0",
            name="ck_bug_resolution_feedback_proposal_index",
        ),
        Index("ix_rag_bug_resolution_feedback_user_id", "user_id"),
        {"schema": RAG_SCHEMA},
    )

    bug_resolution_feedback_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    bug_resolution_suggestion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    rating: Mapped[Rating] = mapped_column(
        string_enum(Rating, "ck_bug_resolution_feedback_rating"), nullable=False
    )
    # The proposal rated (null: the suggestion as a whole)
    proposal_index: Mapped[int | None] = mapped_column(SmallInteger)
    comment: Mapped[str | None] = mapped_column(String(1000))
    created_at: Mapped[datetime.datetime] = created_at_column()
    updated_at: Mapped[datetime.datetime] = updated_at_column()
