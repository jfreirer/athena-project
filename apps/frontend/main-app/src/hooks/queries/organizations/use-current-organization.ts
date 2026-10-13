import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { currentOrganizationQueryOptions } from './organizations.query'

/** Details of the active organization (the one sent as `X-Organization-Id`). */
export function useCurrentOrganization() {
  const organizationId = useActiveOrganizationId()
  return useQuery(currentOrganizationQueryOptions(organizationId))
}
