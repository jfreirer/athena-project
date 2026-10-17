import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toListParams, toPage, type ListRequest, type PageDto } from '@/lib/http/pagination'
import type {
  Team,
  TeamDto,
  TeamInput,
  TeamMember,
  TeamMemberDto,
  TeamStats,
  TeamStatsDto,
  TeamSummary,
  TeamSummaryDto,
} from './teams.types'

function toTeam(dto: TeamDto): Team {
  return {
    id: dto.team_id,
    name: dto.name,
    description: dto.description,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

function toTeamSummary(dto: TeamSummaryDto): TeamSummary {
  return { ...toTeam(dto), memberCount: dto.member_count }
}

function toTeamMember(dto: TeamMemberDto): TeamMember {
  return {
    id: dto.user_id,
    email: dto.email,
    fullName: dto.full_name,
    addedAt: dto.added_at,
  }
}

/** Fields the team list can be sorted by (`TeamSort` in the API). Default: name. */
export type TeamSortField = 'name' | 'member_count' | 'created_at'
export const TEAM_SORT_FIELDS: readonly TeamSortField[] = ['name', 'member_count', 'created_at']

/** A page of teams, optionally filtered by name or description. */
export type TeamsRequest = ListRequest<TeamSortField>

/**
 * Teams of the active organization (`X-Organization-Id`). Reads: any member.
 * Writes: admin or superadmin. A team of another organization answers 404.
 */
export const teamsService = {
  getTeam: async (teamId: string, signal?: AbortSignal) =>
    toTeam(await domainApiClient.get<TeamDto>(`/teams/${teamId}`, { signal })),

  /** Every member of the team, ordered by name. */
  getTeamMembers: async (teamId: string, signal?: AbortSignal) =>
    (await domainApiClient.get<TeamMemberDto[]>(`/teams/${teamId}/members`, { signal })).map(
      toTeamMember,
    ),

  createTeam: async (input: TeamInput) =>
    toTeam(await domainApiClient.post<TeamDto>('/teams', input)),

  updateTeam: async (teamId: string, input: Partial<TeamInput>) =>
    toTeam(await domainApiClient.patch<TeamDto>(`/teams/${teamId}`, input)),

  /** Also removes every membership of the team. */
  deleteTeam: (teamId: string) => domainApiClient.delete<void>(`/teams/${teamId}`),

  /** The user must be a member of the organization. */
  addTeamMember: async (teamId: string, userId: string) =>
    toTeamMember(
      await domainApiClient.post<TeamMemberDto>(`/teams/${teamId}/members`, { user_id: userId }),
    ),

  removeTeamMember: (teamId: string, userId: string) =>
    domainApiClient.delete<void>(`/teams/${teamId}/members/${userId}`),

  /** One page of teams with their number of members (by name unless `request.sort`). */
  getTeams: async (request: TeamsRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<TeamSummaryDto>>('/teams', {
        params: toListParams(request),
        signal,
      }),
      toTeamSummary,
    ),

  getStats: async (signal?: AbortSignal): Promise<TeamStats> => {
    const dto = await domainApiClient.get<TeamStatsDto>('/teams/stats', { signal })
    return {
      teams: dto.teams,
      emptyTeams: dto.empty_teams,
      largestTeam: dto.largest_team,
      averageTeamSize: dto.average_team_size,
      membersTotal: dto.members_total,
      membersWithTeam: dto.members_with_team,
      membersWithoutTeam: dto.members_without_team,
    }
  },
}
