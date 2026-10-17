import type { TeamsRequest } from '@/services/teams/teams.service'

/** Every key includes the organization id, so switching never shows another tenant's data. */
export const teamsKeys = {
  all: ['teams'] as const,
  lists: () => [...teamsKeys.all, 'list'] as const,
  list: (organizationId: string | null, { page, pageSize, search = '', sort, order }: TeamsRequest) =>
    [...teamsKeys.lists(), organizationId, page, pageSize, search, sort, order] as const,
  stats: (organizationId: string | null) => [...teamsKeys.all, 'stats', organizationId] as const,
  details: () => [...teamsKeys.all, 'detail'] as const,
  /** A team and everything below it (its members). */
  detail: (organizationId: string | null, teamId: string) =>
    [...teamsKeys.details(), organizationId, teamId] as const,
  members: (organizationId: string | null, teamId: string) =>
    [...teamsKeys.detail(organizationId, teamId), 'members'] as const,
}
