import datetime
import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from .models import Rating, SuggestionStage, SuggestionStatus

Confidence = Literal["high", "medium", "low"]


# LLM OUTPUT


class ProposalOutput(BaseModel):
    title: str = Field(description="Resumen de la propuesta en una frase")
    probable_cause: str = Field(description="Causa probable del bug, según los bugs de referencia")
    steps: list[str] = Field(description="Pasos concretos para resolverlo")
    confidence: Confidence
    reference_keys: list[str] = Field(
        description="Claves (p. ej. ATH-12) de los bugs de referencia en los que se basa"
    )


class ProposalsOutput(BaseModel):
    proposals: list[ProposalOutput]


# API


class UserRefRead(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str | None


class SimilarBugRead(BaseModel):
    task_id: uuid.UUID
    key: str
    title: str
    project_id: uuid.UUID
    project_name: str
    similarity: float
    # fixed, or null: resolution not documented
    resolution: str | None
    root_cause: str | None
    resolution_summary: str | None
    fixed_in_version: str | None
    closed_at: datetime.datetime | None


class ProposalRead(BaseModel):
    title: str
    probable_cause: str
    steps: list[str]
    confidence: Confidence
    # Keys of the similar bugs it is based on (always at least one)
    reference_keys: list[str]


class FeedbackRead(BaseModel):
    rating: Rating
    proposal_index: int | None
    comment: str | None


class SuggestionRead(BaseModel):
    bug_resolution_suggestion_id: uuid.UUID
    # pending | generating | ready | no_references | failed
    status: SuggestionStatus
    # searching | reading | drafting (while generating)
    stage: SuggestionStage | None
    similar_bugs: list[SimilarBugRead]
    proposals: list[ProposalRead]
    requested_by: UserRefRead | None
    # Rating of the current user (null: not rated)
    my_feedback: FeedbackRead | None
    created_at: datetime.datetime
    finished_at: datetime.datetime | None


class SuggestionCreate(BaseModel):
    # Ignore the last proposals for the same unchanged bug and generate new ones
    force: bool = False


class FeedbackInput(BaseModel):
    rating: Rating
    proposal_index: int | None = Field(default=None, ge=0, le=9)
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None
