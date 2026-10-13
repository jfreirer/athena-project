import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toPage, toPageParams, type PageDto, type PageRequest } from '@/lib/http/pagination'
import { toOrganization } from './organizations.mappers'
import type {
  OrganizationAdmin,
  OrganizationAdminDto,
  OrganizationBaseDto,
  OrganizationDto,
  OrganizationInput,
} from './organizations.types'

/** Targets a specific organization instead of the active one. */
const tenantHeader = (organizationId: string) => ({ 'X-Organization-Id': organizationId })

export const organizationsService = {
  /** Organizations the current user belongs to, with their role in each one. Every one for a superadmin. */
  getOrganizations: async (signal?: AbortSignal) =>
    (await domainApiClient.get<OrganizationDto[]>('/organizations', { signal })).map(toOrganization),

  /** Superadmin only. One page of every organization, with its number of members. */
  getAllOrganizations: async (request: PageRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<OrganizationAdminDto>>('/organizations/all', {
        params: toPageParams(request),
        signal,
      }),
      (dto): OrganizationAdmin => ({ ...toOrganization(dto), memberCount: dto.member_count }),
    ),

  /** Organization selected through the `X-Organization-Id` header. */
  getCurrentOrganization: async (organizationId: string, signal?: AbortSignal) =>
    toOrganization(
      await domainApiClient.get<OrganizationDto>('/organizations/current', {
        headers: tenantHeader(organizationId),
        signal,
      }),
    ),

  /** Superadmin only. */
  createOrganization: async (input: OrganizationInput) =>
    toOrganization(await domainApiClient.post<OrganizationBaseDto>('/organizations', input)),

  /** Admin of the organization or superadmin. */
  updateOrganization: async (organizationId: string, input: Partial<OrganizationInput>) =>
    toOrganization(
      await domainApiClient.patch<OrganizationDto>('/organizations/current', input, {
        headers: tenantHeader(organizationId),
      }),
    ),

  /** Superadmin only. Fails with 409 while the organization has members or data. */
  deleteOrganization: (organizationId: string) =>
    domainApiClient.delete<void>(`/organizations/${organizationId}`),
}
