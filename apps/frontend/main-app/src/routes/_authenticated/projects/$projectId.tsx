import { createFileRoute } from '@tanstack/react-router'

import { ProjectBreadcrumb } from '@/pages/projects/project-breadcrumb'
import { ProjectDetailPage } from '@/pages/projects/project-detail-page'

// Visible to the project's members and to organization admins (404 otherwise);
// managing it is gated inside.
export const Route = createFileRoute('/_authenticated/projects/$projectId')({
  staticData: { breadcrumb: ProjectBreadcrumb },
  component: ProjectDetailRoute,
})

function ProjectDetailRoute() {
  const { projectId } = Route.useParams()
  return <ProjectDetailPage projectId={projectId} />
}
