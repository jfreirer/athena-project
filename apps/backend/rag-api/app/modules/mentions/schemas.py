import uuid

from pydantic import BaseModel


class Mention(BaseModel):
    """A task, or a comment on one, whose text names this work item."""

    task_id: uuid.UUID
    # ATH-12 of the task that names the item
    key: str
    title: str
    project_id: uuid.UUID
    project_key: str
    project_name: str
    # The text around the key
    excerpt: str
