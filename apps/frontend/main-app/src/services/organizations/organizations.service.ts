import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toOrganization } from './organizations.mappers'
import type { OrganizationDto } from './organizations.types'

export const organizationsService = {
  /** Organizations the current user belongs to, with their role in each one. */
  getOrganizations: async (signal?: AbortSignal) =>
    (await domainApiClient.get<OrganizationDto[]>('/organizations', { signal })).map(toOrganization),

  /** Organization selected through the `X-Organization-Id` header. */
  getCurrentOrganization: async (organizationId: string, signal?: AbortSignal) =>
    toOrganization(
      await domainApiClient.get<OrganizationDto>('/organizations/current', {
        headers: { 'X-Organization-Id': organizationId },
        signal,
      }),
    ),
}
