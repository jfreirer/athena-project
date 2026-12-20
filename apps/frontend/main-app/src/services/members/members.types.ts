import type { OrganizationRole } from '@/services/organizations/organizations.types'

/** `OrganizationMemberRead` in the domain API. */
export interface MemberDto {
  user_id: string
  email: string
  full_name: string | null
  disabled: boolean
  is_superadmin: boolean
  role: OrganizationRole
  joined_at: string
}

export interface Member {
  id: string
  email: string
  fullName: string | null
  disabled: boolean
  /** Platform role of the account: only a superadmin creates, edits or removes one. */
  isSuperadmin: boolean
  role: OrganizationRole
  joinedAt: string
}

/** `MemberTeamRead` in the domain API: a team the member belongs to. */
export interface MemberTeamDto {
  team_id: string
  name: string
  description: string | null
  added_at: string
}

export interface MemberTeam {
  id: string
  name: string
  description: string | null
  /** When the member was added to the team. */
  addedAt: string
}

/** `OrganizationMemberDetail` in the domain API. */
export interface MemberDetailDto extends MemberDto {
  teams: MemberTeamDto[]
}

export interface MemberDetail extends Member {
  teams: MemberTeam[]
}

/** `MemberStats` in the domain API: KPIs over every member of the organization. */
export interface MemberStatsDto {
  total: number
  admins: number
  members: number
  active: number
  disabled: number
  recent: number
  recent_days: number
}

export interface MemberStats {
  total: number
  admins: number
  members: number
  active: number
  disabled: number
  /** Joined in the last `recentDays` days. */
  recent: number
  recentDays: number
}

/**
 * `POST /members`. If the email belongs to an existing user, `fullName` and `password`
 * are ignored. Otherwise `password` is required and the user is created.
 */
export interface MemberChanges {
  /** Role in the active organization. */
  role?: OrganizationRole
  /** `null` or blank clears the name (the email is shown instead). */
  fullName?: string | null
}

export interface AddMemberInput {
  email: string
  role: OrganizationRole
  fullName?: string | null
  password?: string | null
  /** Creates the account as a superadmin (superadmin only; ignored for an existing user). */
  isSuperadmin?: boolean
}
