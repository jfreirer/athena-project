"""Reusable ORM building blocks shared by domain modules."""

import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


class OrganizationScopedMixin:
    """Adds the tenant column (``organization_id``) to a model.

    Every table that belongs to a tenant must use this mixin. Deleting an
    organization is restricted while it still owns rows.
    The FK is declared by name so ``core`` does not import domain modules.
    """

    @declared_attr
    def organization_id(cls) -> Mapped[uuid.UUID]:
        return mapped_column(
            UUID(as_uuid=True),
            ForeignKey("core.organizations.organization_id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        )


def audit_user_column(fk_name: str) -> Mapped[uuid.UUID | None]:
    """Audit column with the user who performed an action.

    Points to users (not memberships) so the record survives the author leaving
    the organization. RESTRICT: a user that appears as author cannot be deleted
    (disable it instead). Nullable only for rows created before auditing existed;
    the service always sets it.
    """
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey("core.users.user_id", name=fk_name, ondelete="RESTRICT"),
        index=True,
    )
