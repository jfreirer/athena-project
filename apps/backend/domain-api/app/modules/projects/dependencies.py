"""Project-level authorization dependencies.

Access model, on top of the organization one (see memberships.dependencies):
- organization admin / superadmin: everything on every project of the organization,
  even without a project role.
- project admin: manages the project (settings and project members).
- project member: works on the project.
- project viewer: read-only access to the project.
- organization member without a project role: the project does not exist for
  them (404, no enumeration).

rag-api replicates these rules (rag-api: app/modules/auth/dependencies.py):
any change here must be made there too.

Use these aliases in routers instead of checking roles by hand (both read the
``project_id`` path parameter):
- ``ProjectViewer``: any role in the project (or organization admin).
- ``ProjectContributor``: project member or admin (or organization admin).
- ``ProjectAdmin``: project admin (or organization admin).
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.core.dependencies import DBSession
from app.modules.memberships.dependencies import CurrentTenant, TenantContext
from app.modules.memberships.models import MembershipRole

from .exceptions import ProjectNotFound
from .models import Project, ProjectRole
from .service import ProjectService


@dataclass(frozen=True, slots=True)
class ProjectContext:
    """Who is acting (tenant), on which project and with which project role."""

    tenant: TenantContext
    project: Project
    # None when an organization admin (or superadmin) is not a member of the project
    role: ProjectRole | None

    @property
    def is_organization_admin(self) -> bool:
        """Organization admins and superadmins (``has_role`` covers both)."""
        return self.tenant.has_role(MembershipRole.ADMIN)

    def has_role(self, minimum: ProjectRole) -> bool:
        """An organization admin has every role in every project of the organization."""
        if self.is_organization_admin:
            return True
        return self.role is not None and self.role.at_least(minimum)


def project_not_found() -> HTTPException:
    # Also returned for projects of other organizations and for projects the user
    # cannot see (no enumeration)
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")


async def get_project_context(
    project_id: uuid.UUID, tenant: CurrentTenant, db: DBSession
) -> ProjectContext:
    try:
        project, role = await ProjectService(db).get_access(
            project_id, tenant.organization_id, tenant.user.user_id
        )
    except ProjectNotFound:
        raise project_not_found()

    context = ProjectContext(tenant=tenant, project=project, role=role)
    if role is None and not context.is_organization_admin:
        raise project_not_found()
    return context


def require_project_role(minimum: ProjectRole) -> Callable[..., Awaitable[ProjectContext]]:
    """Dependency factory: ``Depends(require_project_role(ProjectRole.ADMIN))``.

    An organization admin (or superadmin) always passes.
    """

    async def check_role(
        context: Annotated[ProjectContext, Depends(get_project_context)],
    ) -> ProjectContext:
        if not context.has_role(minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires project role '{minimum}' or higher",
            )
        return context

    return check_role


ProjectViewer = Annotated[ProjectContext, Depends(get_project_context)]
ProjectContributor = Annotated[
    ProjectContext, Depends(require_project_role(ProjectRole.MEMBER))
]
ProjectAdmin = Annotated[ProjectContext, Depends(require_project_role(ProjectRole.ADMIN))]
