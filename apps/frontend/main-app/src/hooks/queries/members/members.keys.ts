import type { MembersRequest } from '@/services/members/members.service'

/** Every key includes the organization id, so switching never shows another tenant's data. */
export const membersKeys = {
  all: ['members'] as const,
  lists: () => [...membersKeys.all, 'list'] as const,
  list: (
    organizationId: string | null,
    { page, pageSize, search = '', sort, order }: MembersRequest,
  ) => [...membersKeys.lists(), organizationId, page, pageSize, search, sort, order] as const,
  stats: (organizationId: string | null) => [...membersKeys.all, 'stats', organizationId] as const,
  details: () => [...membersKeys.all, 'detail'] as const,
  detail: (organizationId: string | null, userId: string) =>
    [...membersKeys.details(), organizationId, userId] as const,
}
