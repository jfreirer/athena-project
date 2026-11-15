import uuid
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.modules.indexing.models import SourceType

MAX_QUERY_LENGTH = 1000
MAX_RESULTS = 50

Query = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUERY_LENGTH)
]


class SearchRequest(BaseModel):
    query: Query
    # Only these kinds of content (default: all)
    source_types: list[SourceType] | None = None
    # Only content of this project (404 if not visible)
    project_id: uuid.UUID | None = None
    # Only content of this work item (its documents, comments, history...)
    task_id: uuid.UUID | None = None
    # Only chunks of this document
    document_id: uuid.UUID | None = None
    limit: int = Field(default=10, ge=1, le=MAX_RESULTS)
    # Drop results below this similarity (0-1)
    min_similarity: float | None = Field(default=None, ge=0, le=1)


class ProjectRef(BaseModel):
    project_id: uuid.UUID
    key: str
    name: str


class DocumentRef(BaseModel):
    document_id: uuid.UUID
    title: str


class SearchResult(BaseModel):
    chunk_id: uuid.UUID
    source_type: SourceType
    # Cosine similarity (1: identical meaning)
    similarity: float
    content: str
    # Where in the source: page, slide, heading, task key, author...
    metadata: dict[str, Any]
    project: ProjectRef | None
    task_id: uuid.UUID | None
    # Key of the work item (ATH-12), if the result is about one
    task_key: str | None
    comment_id: uuid.UUID | None
    document: DocumentRef | None


class SearchResponse(BaseModel):
    results: list[SearchResult]
