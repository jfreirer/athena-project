import { useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'

import { authKeys } from '@/hooks/queries/auth/auth.keys'
import { organizationsKeys } from '@/hooks/queries/organizations/organizations.keys'
import {
  getActiveOrganizationId,
  setActiveOrganizationId,
} from '@/lib/organizations/active-organization'

/**
 * Changes the active organization (sent as `X-Organization-Id`) and refetches every
 * query that may depend on it. User-scoped data (current user, my organizations) is kept.
 */
export function useSwitchOrganization() {
  const queryClient = useQueryClient()

  return useCallback(
    (organizationId: string) => {
      if (organizationId === getActiveOrganizationId()) return
      setActiveOrganizationId(organizationId)
      void queryClient.invalidateQueries({
        predicate: ({ queryKey }) =>
          queryKey[0] !== authKeys.all[0] &&
          !(queryKey[0] === organizationsKeys.all[0] && queryKey[1] === organizationsKeys.lists()[1]),
      })
    },
    [queryClient],
  )
}
