import { keepPreviousData, useQuery } from '@tanstack/react-query'

import type { PageRequest } from '@/lib/http/pagination'
import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

/** Superadmin only: one page of every organization of the platform. */
export function useAllOrganizations(request: PageRequest) {
  return useQuery({
    queryKey: organizationsKeys.admin(request),
    queryFn: ({ signal }) => organizationsService.getAllOrganizations(request, signal),
    // Keep the current page on screen while the next one loads
    placeholderData: keepPreviousData,
  })
}
