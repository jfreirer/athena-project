import type { OrganizationsRequest } from '@/services/organizations/organizations.service'

export const organizationsKeys = {
  all: ['organizations'] as const,
  lists: () => [...organizationsKeys.all, 'list'] as const,
  list: () => [...organizationsKeys.lists()] as const,
  /** Paginated platform listing (superadmin). Not tied to the active organization. */
  admin: ({ page, pageSize, search = '', sort, order }: OrganizationsRequest) =>
    [...organizationsKeys.all, 'admin', page, pageSize, search, sort, order] as const,
  currents: () => [...organizationsKeys.all, 'current'] as const,
  current: (organizationId: string | null) => [...organizationsKeys.currents(), organizationId] as const,
}
