import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { membersService, type MembersRequest } from '@/services/members/members.service'
import { membersKeys } from './members.keys'

/** One page of members of the active organization (optionally filtered by `search`). */
export function useMembers(request: MembersRequest, options?: { enabled?: boolean }) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: membersKeys.list(organizationId, request),
    queryFn: ({ signal }) => membersService.getMembers(request, signal),
    enabled: !!organizationId && (options?.enabled ?? true),
    // Keep the current page on screen while the next one loads, but never across
    // organizations (that would briefly show another tenant's members)
    placeholderData: (previous, previousQuery) =>
      previousQuery?.queryKey[2] === organizationId ? previous : undefined,
  })
}
