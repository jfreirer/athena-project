import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

/** Details of the active organization (the one sent as `X-Organization-Id`). */
export function useCurrentOrganization() {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: organizationsKeys.current(organizationId),
    queryFn: ({ signal }) => organizationsService.getCurrentOrganization(organizationId!, signal),
    enabled: !!organizationId,
  })
}
