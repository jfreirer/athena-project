"""Finished tasks of a project with their estimate and real logged time, from domain-api
(the same data as the effort of the estimates, for every finished item of the project)."""

import uuid
from typing import Annotated, Any, Protocol

from fastapi import Depends

from app.core.domain_api_client import DomainApiClient


class FinishedEstimatesSource(Protocol):
    async def finished_estimates(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, limit: int
    ) -> list[dict[str, Any]]: ...


class DomainApiFinishedEstimates:
    async def finished_estimates(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, limit: int
    ) -> list[dict[str, Any]]:
        async with DomainApiClient() as client:
            response = await client.post(
                "/internal/projects/estimate-candidates",
                {
                    "organization_id": str(organization_id),
                    "project_id": str(project_id),
                    "limit": limit,
                },
            )
        return [
            {
                **item,
                "task_id": uuid.UUID(item["task_id"]),
                "project_id": uuid.UUID(item["project_id"]),
            }
            for item in response["items"]
        ]


def get_finished_estimates_source() -> FinishedEstimatesSource:
    return DomainApiFinishedEstimates()


FinishedEstimates = Annotated[FinishedEstimatesSource, Depends(get_finished_estimates_source)]
