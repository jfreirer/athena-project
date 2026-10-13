import uuid
from collections.abc import Sequence

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .exceptions import DomainAlreadyInUse, OrganizationNotEmpty, OrganizationNotFound
from .models import Organization
from .repository import OrganizationRepository
from .schemas import OrganizationCreate, OrganizationUpdate


class OrganizationService:
    """Organization use cases. Only flushes: the caller (router/script) commits.

    Authorization is the caller's job: create/delete/get_all are superadmin-only.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = OrganizationRepository(db)

    async def get_all(self) -> Sequence[Organization]:
        return await self.repository.get_all()

    async def get_by_id(self, organization_id: uuid.UUID) -> Organization | None:
        return await self.repository.get_by_id(organization_id)

    async def get(self, organization_id: uuid.UUID) -> Organization:
        organization = await self.repository.get_by_id(organization_id)
        if organization is None:
            raise OrganizationNotFound(organization_id)
        return organization

    async def create(self, data: OrganizationCreate) -> Organization:
        if data.domain is not None and await self.repository.get_by_domain(data.domain) is not None:
            raise DomainAlreadyInUse(data.domain)

        organization = Organization(name=data.name, domain=data.domain)
        try:
            # Savepoint: a concurrent duplicate must not invalidate the caller's transaction
            async with self.db.begin_nested():
                await self.repository.add(organization)
        except IntegrityError as exc:
            raise DomainAlreadyInUse(data.domain or "") from exc

        await self.db.refresh(organization)  # load server-side defaults (ids, timestamps)
        return organization

    async def update(self, organization_id: uuid.UUID, data: OrganizationUpdate) -> Organization:
        organization = await self.get(organization_id)
        # Only values that actually differ: a no-op PATCH must not touch updated_at
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if getattr(organization, field) != value
        }
        if not changes:
            return organization

        new_domain = changes.get("domain")
        if new_domain is not None and await self.repository.get_by_domain(new_domain) is not None:
            raise DomainAlreadyInUse(new_domain)

        try:
            async with self.db.begin_nested():
                for field, value in changes.items():
                    setattr(organization, field, value)
                organization.updated_at = func.now()
                await self.db.flush()
        except IntegrityError as exc:
            raise DomainAlreadyInUse(new_domain or "") from exc

        await self.db.refresh(organization)  # load updated_at
        return organization

    async def delete(self, organization_id: uuid.UUID) -> None:
        """Only empty organizations can be deleted: every tenant-scoped table
        references the organization with ON DELETE RESTRICT."""
        organization = await self.get(organization_id)
        try:
            async with self.db.begin_nested():
                await self.repository.delete(organization)
        except IntegrityError as exc:
            raise OrganizationNotEmpty(organization_id) from exc
