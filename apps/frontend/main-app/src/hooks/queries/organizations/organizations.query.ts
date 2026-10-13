import { queryOptions } from '@tanstack/react-query'

import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

export const organizationsQueryOptions = () =>
  queryOptions({
    queryKey: organizationsKeys.list(),
    queryFn: ({ signal }) => organizationsService.getOrganizations(signal),
  })

/** Details of an organization (sent as `X-Organization-Id`) with the user's role in it. */
export const currentOrganizationQueryOptions = (organizationId: string | null) =>
  queryOptions({
    queryKey: organizationsKeys.current(organizationId),
    queryFn: ({ signal }) => organizationsService.getCurrentOrganization(organizationId!, signal),
    enabled: !!organizationId,
  })
