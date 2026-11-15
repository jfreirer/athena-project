"""Effort of work items (real logged time, estimate, status), read from domain-api.

domain-api computes it (time entries of the item and its subtasks): rag-api does
not duplicate that logic. Always limited to the organization and projects already
authorized for the user.
"""

import uuid
from collections.abc import Sequence
from typing import Annotated, Any, Protocol

from fastapi import Depends

from app.core.domain_api_client import DomainApiClient

# Ids per internal request (domain-api's limit)
MAX_IDS = 500


class EffortSource(Protocol):
    async def task_effort(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        """One item per task found: task_id, project_id, project_name, key, type,
        title, status_category, estimate_minutes, actual_minutes."""
        ...


class DomainApiEffort:
    async def task_effort(
        self,
        organization_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        if not task_ids or not project_ids:
            return []
        items = []
        async with DomainApiClient() as client:
            # domain-api accepts up to MAX_IDS ids per request
            for start in range(0, len(task_ids), MAX_IDS):
                response = await client.post(
                    "/internal/tasks/effort",
                    {
                        "organization_id": str(organization_id),
                        "project_ids": [str(project_id) for project_id in project_ids[:MAX_IDS]],
                        "task_ids": [str(task_id) for task_id in task_ids[start : start + MAX_IDS]],
                    },
                )
                items.extend(response["items"])
        return [
            {
                **item,
                "task_id": uuid.UUID(item["task_id"]),
                "project_id": uuid.UUID(item["project_id"]),
            }
            for item in items
        ]


def get_effort_source() -> EffortSource:
    return DomainApiEffort()


Effort = Annotated[EffortSource, Depends(get_effort_source)]
