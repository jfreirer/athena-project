import { useQuery } from '@tanstack/react-query'
import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'
import type { OrganizationFilters } from '@/services/organizations/organizations.types'

export function useOrganizations(filters?: OrganizationFilters) {
  return useQuery({
    queryKey: organizationsKeys.list(filters),
    queryFn: () => organizationsService.getOrganizations(filters),
  })
}
