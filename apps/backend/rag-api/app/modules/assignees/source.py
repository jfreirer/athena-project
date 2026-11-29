"""Assignees of work items (who has them and whether they are finished), read from
domain-api. Always limited to the organization and projects already authorized for the
user, like the effort of the estimates."""

import uuid
from collections.abc import Sequence
from typing import Annotated, Any, Protocol

from fastapi import Depends

from app.core.domain_api_client import DomainApiClient

# Ids per internal request (domain-api's limit)
MAX_IDS = 500


class AssigneeSource(Protocol):
    async def task_assignees(
        self,
        organization_id: uuid.UUID,
        project_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        """One item per task found: task_id, status_category, assignee_id (None when
        unassigned), assignee_name and assignee_is_member (member of ``project_id``)."""
        ...


class DomainApiAssignees:
    async def task_assignees(
        self,
        organization_id: uuid.UUID,
        project_id: uuid.UUID,
        project_ids: Sequence[uuid.UUID],
        task_ids: Sequence[uuid.UUID],
    ) -> list[dict[str, Any]]:
        if not task_ids or not project_ids:
            return []
        items = []
        async with DomainApiClient() as client:
            for start in range(0, len(task_ids), MAX_IDS):
                response = await client.post(
                    "/internal/tasks/assignees",
                    {
                        "organization_id": str(organization_id),
                        "project_id": str(project_id),
                        "project_ids": [str(project_id) for project_id in project_ids[:MAX_IDS]],
                        "task_ids": [str(task_id) for task_id in task_ids[start : start + MAX_IDS]],
                    },
                )
                items.extend(response["items"])
        return [
            {
                **item,
                "task_id": uuid.UUID(item["task_id"]),
                "assignee_id": uuid.UUID(item["assignee_id"]) if item["assignee_id"] else None,
            }
            for item in items
        ]


def get_assignee_source() -> AssigneeSource:
    return DomainApiAssignees()


Assignees = Annotated[AssigneeSource, Depends(get_assignee_source)]
