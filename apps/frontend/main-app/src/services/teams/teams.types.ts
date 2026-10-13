/** `TeamSummaryRead` in the domain API: a team in a listing. */
export interface TeamSummaryDto {
  team_id: string
  organization_id: string
  name: string
  description: string | null
  created_by: string | null
  updated_by: string | null
  created_at: string
  updated_at: string
  member_count: number
}

export interface TeamSummary extends Team {
  memberCount: number
}

/** `TeamRead` in the domain API. */
export type TeamDto = Omit<TeamSummaryDto, 'member_count'>

export interface Team {
  id: string
  name: string
  description: string | null
  createdAt: string
  updatedAt: string
}

/** Body of `POST /teams` and `PATCH /teams/{id}`. */
export interface TeamInput {
  name: string
  /** Empty or null clears it. */
  description: string | null
}

/** `TeamMemberRead` in the domain API. */
export interface TeamMemberDto {
  user_id: string
  email: string
  full_name: string | null
  added_at: string
  added_by: string | null
}

export interface TeamMember {
  id: string
  email: string
  fullName: string | null
  addedAt: string
}

/** `TeamStats` in the domain API. */
export interface TeamStatsDto {
  teams: number
  empty_teams: number
  largest_team: number
  average_team_size: number
  members_total: number
  members_with_team: number
  members_without_team: number
}

export interface TeamStats {
  teams: number
  /** Teams without members. */
  emptyTeams: number
  /** Members of the largest team. */
  largestTeam: number
  /** Average members per team (0 without teams). */
  averageTeamSize: number
  /** Members of the organization. */
  membersTotal: number
  /** Members that belong to at least one team. */
  membersWithTeam: number
  /** Members that belong to no team. */
  membersWithoutTeam: number
}
