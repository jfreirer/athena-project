import { createFileRoute } from '@tanstack/react-router'

import { ProjectBreadcrumb } from '@/pages/projects/project-breadcrumb'
import { ProjectGate } from '@/pages/projects/project-gate'

// Every page of a project. Visible to its members and to organization admins (404
// otherwise); what each one can do inside is gated by its project role.
export const Route = createFileRoute('/_authenticated/projects/$projectId')({
  staticData: { breadcrumb: ProjectBreadcrumb },
  component: ProjectRoute,
})

function ProjectRoute() {
  const { projectId } = Route.useParams()
  return <ProjectGate projectId={projectId} />
}
