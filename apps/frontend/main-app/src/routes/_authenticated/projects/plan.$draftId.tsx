import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { ProjectPlanPage } from '@/pages/projects/project-plan-page'

/** Review of a planning proposed for a new project: organization admins only. */
export const Route = createFileRoute('/_authenticated/projects/plan/$draftId')({
  beforeLoad: ({ context }) => ensurePermission(context, 'projects:create'),
  staticData: { breadcrumb: 'Nueva planificación' },
  component: ProjectPlanRoute,
})

function ProjectPlanRoute() {
  const { draftId } = Route.useParams()
  return <ProjectPlanPage key={draftId} draftId={draftId} />
}
