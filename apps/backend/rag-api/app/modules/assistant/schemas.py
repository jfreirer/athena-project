import uuid
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.modules.indexing.models import SourceType

# Longest question a person can send.
MAX_MESSAGE_LENGTH = 4000
# A reply is the LLM output, so it can be longer than what a person may type.
MAX_RESPONSE_LENGTH = 20000
MAX_HISTORY_MESSAGES = 50

Query = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=MAX_MESSAGE_LENGTH,
    ),
]


class SourceRead(BaseModel):
    source_type: SourceType
    similarity: float
    content: str
    metadata: dict[str, Any]
    project_id: uuid.UUID | None
    task_id: uuid.UUID | None
    task_key: str | None
    comment_id: uuid.UUID | None
    document_id: uuid.UUID | None


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(min_length=1, max_length=MAX_RESPONSE_LENGTH)]


class QueryInput(BaseModel):
    """A question. The caller sends the previous turns; nothing is stored."""

    query: Query
    project_id: uuid.UUID | None = None
    history: list[HistoryMessage] = Field(default_factory=list, max_length=MAX_HISTORY_MESSAGES)


class QueryResponse(BaseModel):
    content: str
    sources: list[SourceRead]
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
