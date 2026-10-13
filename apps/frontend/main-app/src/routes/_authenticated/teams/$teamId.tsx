import { createFileRoute } from '@tanstack/react-router'

import { TeamBreadcrumb } from '@/pages/teams/team-breadcrumb'
import { TeamDetailPage } from '@/pages/teams/team-detail-page'

// Every member of the active organization can see a team; managing it is gated inside.
export const Route = createFileRoute('/_authenticated/teams/$teamId')({
  staticData: { breadcrumb: TeamBreadcrumb },
  component: TeamDetailRoute,
})

function TeamDetailRoute() {
  const { teamId } = Route.useParams()
  return <TeamDetailPage teamId={teamId} />
}
