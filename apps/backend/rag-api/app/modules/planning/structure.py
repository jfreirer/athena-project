"""Structure of the reference projects (epics, tasks, estimates and real time),
read from domain-api. Always limited to the organization and to projects already
authorized for the user."""

import uuid
from collections.abc import Sequence
from typing import Annotated, Any, Protocol

from fastapi import Depends

from app.core.domain_api_client import DomainApiClient


class StructureSource(Protocol):
    async def project_structure(
        self, organization_id: uuid.UUID, project_ids: Sequence[uuid.UUID]
    ) -> list[dict[str, Any]]: ...


class DomainApiStructure:
    async def project_structure(
        self, organization_id: uuid.UUID, project_ids: Sequence[uuid.UUID]
    ) -> list[dict[str, Any]]:
        if not project_ids:
            return []
        async with DomainApiClient() as client:
            response = await client.post(
                "/internal/projects/structure",
                {
                    "organization_id": str(organization_id),
                    "project_ids": [str(project_id) for project_id in project_ids],
                },
            )
        return response["projects"]


def get_structure_source() -> StructureSource:
    return DomainApiStructure()


Structure = Annotated[StructureSource, Depends(get_structure_source)]
