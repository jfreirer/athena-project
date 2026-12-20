"""Bug data read from domain-api: the bug a proposal is asked for, and the
resolved bugs used as references (with how they were resolved). Always limited to
the organization and projects already authorized for the user."""

import uuid
from collections.abc import Sequence
from typing import Annotated, Any, Protocol

from fastapi import Depends

from app.core.config import settings
from app.core.domain_api_client import DomainApiClient


class BugSource(Protocol):
    async def snapshot(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, number: int
    ) -> dict[str, Any]:
        """Raises DomainApiError(404) if the item does not exist in the project."""
        ...

    async def resolution_context(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        """Of ``task_ids``, the resolved bugs usable as references."""
        ...


class DomainApiBugs:
    async def snapshot(
        self, organization_id: uuid.UUID, project_id: uuid.UUID, number: int
    ) -> dict[str, Any]:
        async with DomainApiClient() as client:
            return await client.post(
                "/internal/bugs/snapshot",
                {
                    "organization_id": str(organization_id),
                    "project_id": str(project_id),
                    "number": number,
                    "max_comments": settings.bug_context_max_comments,
                },
            )

    async def resolution_context(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        if not task_ids or not project_ids:
            return []
        async with DomainApiClient() as client:
            response = await client.post(
                "/internal/bugs/resolution-context",
                {
                    "organization_id": str(organization_id),
                    "project_ids": [str(project_id) for project_id in project_ids],
                    "task_ids": [str(task_id) for task_id in task_ids],
                    "max_comments": settings.bug_context_max_comments,
                },
            )
        return response["items"]


def get_bug_source() -> BugSource:
    return DomainApiBugs()


Bugs = Annotated[BugSource, Depends(get_bug_source)]
