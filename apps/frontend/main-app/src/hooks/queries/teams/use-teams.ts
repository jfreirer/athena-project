import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import type { PageRequest } from '@/lib/http/pagination'
import { teamsService } from '@/services/teams/teams.service'
import { teamsKeys } from './teams.keys'

/** One page of teams of the active organization. */
export function useTeams(request: PageRequest) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: teamsKeys.list(organizationId, request),
    queryFn: ({ signal }) => teamsService.getTeams(request, signal),
    enabled: !!organizationId,
    // Keep the current page on screen while the next one loads, but never across organizations
    placeholderData: (previous, previousQuery) =>
      previousQuery?.queryKey[2] === organizationId ? previous : undefined,
  })
}
