import { useParams } from "@tanstack/react-router"

import { useTeam } from "@/hooks/queries/teams/use-team"

/** Breadcrumb of the team detail: the team's name (shares the page's query). */
export function TeamBreadcrumb() {
  const { teamId } = useParams({ from: "/_authenticated/teams/$teamId" })
  const team = useTeam(teamId)
  return team.data?.name ?? "Equipo"
}
