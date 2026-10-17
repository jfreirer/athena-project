import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { teamsService } from '@/services/teams/teams.service'
import { teamsKeys } from './teams.keys'

/** Every member of a team of the active organization. */
export function useTeamMembers(teamId: string) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: teamsKeys.members(organizationId, teamId),
    queryFn: ({ signal }) => teamsService.getTeamMembers(teamId, signal),
    enabled: !!organizationId,
  })
}
