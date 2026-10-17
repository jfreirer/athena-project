import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { membersService } from '@/services/members/members.service'
import { membersKeys } from './members.keys'

/** A member of the active organization and its teams. 404 if it is not a member. */
export function useMember(userId: string) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: membersKeys.detail(organizationId, userId),
    queryFn: ({ signal }) => membersService.getMember(userId, signal),
    enabled: !!organizationId,
  })
}
