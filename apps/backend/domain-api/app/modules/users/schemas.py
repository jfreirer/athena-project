import datetime
import uuid

from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# A blank name is stored as NULL
FullName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=255),
    AfterValidator(lambda value: value or None),
]


class UserRead(BaseModel):
    """Public representation of a user. Never exposes the password hash."""

    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    email: str
    full_name: str | None
    disabled: bool
    is_superadmin: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime


class UserCreate(BaseModel):
    """Schema for creating a new user."""
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class ProfileUpdate(BaseModel):
    """Partial update of the current user's own profile: only the fields sent change.

    Changing the email (the login identifier) requires ``current_password``.
    """

    full_name: FullName | None = None
    email: EmailStr | None = Field(default=None, max_length=255)
    # Not limited to 8 chars: it is only verified, and older passwords may be shorter
    current_password: str | None = Field(default=None, max_length=128)

    @field_validator("email")
    @classmethod
    def email_not_null(cls, value: str | None) -> str:
        # Validators do not run on defaults, so this only rejects an explicit null
        if value is None:
            raise ValueError("email cannot be null")
        return value


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def new_differs_from_current(self) -> "PasswordChange":
        if self.new_password == self.current_password:
            raise ValueError("The new password must be different from the current one")
        return self
