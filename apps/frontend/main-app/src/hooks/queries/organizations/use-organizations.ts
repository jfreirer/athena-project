import { useQuery } from '@tanstack/react-query'
import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

export function useOrganizations() {
  return useQuery({
    queryKey: organizationsKeys.list(),
    queryFn: ({ signal }) => organizationsService.getOrganizations(signal),
  })
}
