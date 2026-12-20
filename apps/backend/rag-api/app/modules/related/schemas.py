import uuid

from pydantic import BaseModel


class RelatedTask(BaseModel):
    task_id: uuid.UUID
    # ATH-12
    key: str
    title: str
    project_id: uuid.UUID
    project_key: str
    project_name: str
    status_category: str
    similarity: float


class RelatedDocument(BaseModel):
    document_id: uuid.UUID
    title: str
    # Null: organization document
    project_id: uuid.UUID | None
    project_key: str | None
    project_name: str | None
    # Set when the document belongs to a work item (ATH-12)
    task_key: str | None
    similarity: float


class RelatedItems(BaseModel):
    # False while the task is not indexed yet (it appears a minute after it is saved)
    indexed: bool
    tasks: list[RelatedTask]
    documents: list[RelatedDocument]
