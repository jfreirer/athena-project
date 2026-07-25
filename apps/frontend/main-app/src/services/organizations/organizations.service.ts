import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type { Organization, OrganizationFilters } from './organizations.types'

export const organizationsService = {
  getOrganizations: (filters?: OrganizationFilters) =>
    domainApiClient.get<Organization[]>('/organizations', { params: filters }),

  getOrganizationById: (id: string) =>
    domainApiClient.get<Organization>(`/organizations/${id}`),
}
