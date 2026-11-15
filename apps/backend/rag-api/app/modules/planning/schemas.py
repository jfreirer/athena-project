import datetime
import uuid
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.modules.estimates.schemas import EstimateSuggestion

from .models import (
    MAX_DESCRIPTION_LENGTH,
    MIN_DESCRIPTION_LENGTH,
    DraftStage,
    DraftStatus,
)

# LLM OUTPUT


class TaskOutput(BaseModel):
    title: str = Field(description="Título de la tarea (máx. 255 caracteres)")
    description: str = Field(description="Qué hay que hacer, en una o dos frases")
    reference_keys: list[str] = Field(
        description="Claves de tareas de los proyectos de referencia en las que se basa (p. ej. ATH-12)"
    )


class EpicOutput(BaseModel):
    title: str = Field(description="Título de la épica (máx. 255 caracteres)")
    description: str = Field(description="Objetivo de la épica")
    rationale: str = Field(description="Por qué se propone, según las referencias")
    reference_keys: list[str] = Field(
        description="Claves de épicas, tareas o proyectos de referencia en los que se basa"
    )
    tasks: list[TaskOutput]


class PlanOutput(BaseModel):
    epics: list[EpicOutput]


# API

Key = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Description = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=MIN_DESCRIPTION_LENGTH, max_length=MAX_DESCRIPTION_LENGTH
    ),
]


class DraftCreate(BaseModel):
    key: Key
    name: Name
    description: Description


class ReferenceProject(BaseModel):
    project_id: uuid.UUID
    key: str
    name: str
    # Combined similarity with the description (0-1)
    score: float
    task_count: int
    estimate_minutes: int
    actual_minutes: int


class ProposedTask(BaseModel):
    title: str
    description: str | None
    reference_keys: list[str]
    estimate: EstimateSuggestion


class ProposedEpic(BaseModel):
    title: str
    description: str | None
    rationale: str | None
    reference_keys: list[str]
    tasks: list[ProposedTask]


class Proposal(BaseModel):
    epics: list[ProposedEpic]


class DraftRead(BaseModel):
    project_plan_draft_id: uuid.UUID
    status: DraftStatus
    stage: DraftStage | None
    key: str
    name: str
    description: str
    references: list[ReferenceProject]
    proposal: Proposal | None
    # Project created from it (applied drafts)
    project_id: uuid.UUID | None
    created_at: datetime.datetime
    finished_at: datetime.datetime | None


class DraftApplied(BaseModel):
    project_id: uuid.UUID
    # What was finally created (the reviewed planning)
    applied_plan: dict[str, Any]
