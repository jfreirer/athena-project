import type { PageRequest } from '@/lib/http/pagination'

export const organizationsKeys = {
  all: ['organizations'] as const,
  lists: () => [...organizationsKeys.all, 'list'] as const,
  list: () => [...organizationsKeys.lists()] as const,
  /** Paginated platform listing (superadmin). Not tied to the active organization. */
  admin: ({ page, pageSize }: PageRequest) =>
    [...organizationsKeys.all, 'admin', page, pageSize] as const,
  currents: () => [...organizationsKeys.all, 'current'] as const,
  current: (organizationId: string | null) => [...organizationsKeys.currents(), organizationId] as const,
}
