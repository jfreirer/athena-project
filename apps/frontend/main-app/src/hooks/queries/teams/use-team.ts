import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { teamsService } from '@/services/teams/teams.service'
import { teamsKeys } from './teams.keys'

/** A team of the active organization. 404 if it belongs to another one (or was deleted). */
export function useTeam(teamId: string) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: teamsKeys.detail(organizationId, teamId),
    queryFn: ({ signal }) => teamsService.getTeam(teamId, signal),
    enabled: !!organizationId,
  })
}
