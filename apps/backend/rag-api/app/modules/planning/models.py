"""Drafts of the planning of a new project (docs/rag/project-planning-plan.md): the
description the user wrote, the similar projects found and the proposed epics and
tasks with their estimates. The table is also the worker's queue."""

import datetime
import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    SmallInteger,
    String,
    Text,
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

MIN_DESCRIPTION_LENGTH = 50
MAX_DESCRIPTION_LENGTH = 2000


class DraftStatus(StrEnum):
    PENDING = "pending"
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"
    # The user created the project from it
    APPLIED = "applied"
    DISCARDED = "discarded"


class DraftStage(StrEnum):
    SEARCHING = "searching"
    READING = "reading"
    PLANNING = "planning"
    ESTIMATING = "estimating"


class ProjectPlanDraft(OrganizationScopedMixin, Base):
    __tablename__ = "project_plan_drafts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["requested_by"],
            ["core.users.user_id"],
            name="fk_project_plan_drafts_requested_by",
            ondelete="RESTRICT",
        ),
        # SET NULL (column): the draft is kept (metrics) if the project is deleted
        ForeignKeyConstraint(
            ["project_id", "organization_id"],
            ["core.projects.project_id", "core.projects.organization_id"],
            name="fk_project_plan_drafts_project_organization",
            ondelete="SET NULL (project_id)",
        ),
        CheckConstraint(
            f"length(description) BETWEEN 1 AND {MAX_DESCRIPTION_LENGTH}",
            name="ck_project_plan_drafts_description",
        ),
        CheckConstraint(
            "status <> 'applied' OR applied_plan IS NOT NULL",
            name="ck_project_plan_drafts_applied",
        ),
        CheckConstraint(
            "attempts >= 0 AND max_attempts > 0 AND attempts <= max_attempts",
            name="ck_project_plan_drafts_attempts",
        ),
        Index(
            "ix_rag_project_plan_drafts_requester_created",
            "organization_id",
            "requested_by",
            "created_at",
        ),
        Index(
            "ix_rag_project_plan_drafts_pending_run_after",
            "run_after",
            postgresql_where=text("status = 'pending'"),
        ),
        Index("ix_rag_project_plan_drafts_project_id", "project_id"),
        {"schema": RAG_SCHEMA},
    )

    project_plan_draft_id: Mapped[uuid.UUID] = uuid_pk()
    # organization_id comes from OrganizationScopedMixin
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # What the user wrote (key and name are only checked by domain-api when applying)
    project_key: Mapped[str] = mapped_column(String(10), nullable=False)
    project_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    # Projects visible for the user when requested: references never come from others
    allowed_project_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False
    )
    status: Mapped[DraftStatus] = mapped_column(
        string_enum(DraftStatus, "ck_project_plan_drafts_status"),
        nullable=False,
        server_default=DraftStatus.PENDING.value,
    )
    stage: Mapped[DraftStage | None] = mapped_column(
        string_enum(DraftStage, "ck_project_plan_drafts_stage")
    )
    # Similar projects used, with their score and totals
    references: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, server_default=text("'[]'::jsonb")
    )
    # Proposed epics and tasks, with estimates and references
    proposal: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # What the user finally created (to measure how much the proposal is edited)
    applied_plan: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    project_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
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
