import { useQuery } from '@tanstack/react-query'
import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

export function useOrganization(id: string) {
  return useQuery({
    queryKey: organizationsKeys.detail(id),
    queryFn: () => organizationsService.getOrganizationById(id),
    enabled: !!id,
  })
}
