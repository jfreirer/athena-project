import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { membersService } from '@/services/members/members.service'
import { membersKeys } from './members.keys'

/** KPIs of the members of the active organization. */
export function useMemberStats() {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: membersKeys.stats(organizationId),
    queryFn: ({ signal }) => membersService.getStats(signal),
    enabled: !!organizationId,
  })
}
