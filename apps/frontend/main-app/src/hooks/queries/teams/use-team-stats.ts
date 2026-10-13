import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { teamsService } from '@/services/teams/teams.service'
import { teamsKeys } from './teams.keys'

/** KPIs of the teams of the active organization. */
export function useTeamStats() {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: teamsKeys.stats(organizationId),
    queryFn: ({ signal }) => teamsService.getStats(signal),
    enabled: !!organizationId,
  })
}
