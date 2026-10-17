import datetime
import uuid
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from .models import MAX_COMMENT_LENGTH

CommentBody = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_COMMENT_LENGTH)
]


class UserRefRead(BaseModel):
    user_id: uuid.UUID
    email: str
    full_name: str | None


class CommentRead(BaseModel):
    comment_id: uuid.UUID
    # Null: a comment on the project itself
    task_id: uuid.UUID | None
    author: UserRefRead
    # Plain text
    body: str
    created_at: datetime.datetime
    # When its text was last edited (null: never)
    edited_at: datetime.datetime | None


class CommentCreate(BaseModel):
    body: CommentBody


class CommentUpdate(BaseModel):
    body: CommentBody
