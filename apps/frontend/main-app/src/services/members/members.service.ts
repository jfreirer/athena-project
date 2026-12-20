import { ApiError } from '@/lib/http/api-error'
import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toListParams, toPage, type ListRequest, type PageDto } from '@/lib/http/pagination'
import type { OrganizationRole } from '@/services/organizations/organizations.types'
import type {
  AddMemberInput,
  Member,
  MemberChanges,
  MemberDetail,
  MemberDetailDto,
  MemberDto,
  MemberStats,
  MemberStatsDto,
} from './members.types'

function toMember(dto: MemberDto): Member {
  return {
    id: dto.user_id,
    email: dto.email,
    fullName: dto.full_name,
    disabled: dto.disabled,
    isSuperadmin: dto.is_superadmin,
    role: dto.role,
    joinedAt: dto.joined_at,
  }
}

function toMemberDetail(dto: MemberDetailDto): MemberDetail {
  return {
    ...toMember(dto),
    teams: dto.teams.map((team) => ({
      id: team.team_id,
      name: team.name,
      description: team.description,
      addedAt: team.added_at,
    })),
  }
}

function toMemberStats(dto: MemberStatsDto): MemberStats {
  return {
    total: dto.total,
    admins: dto.admins,
    members: dto.members,
    active: dto.active,
    disabled: dto.disabled,
    recent: dto.recent,
    recentDays: dto.recent_days,
  }
}

/** Fields the member list can be sorted by (`MemberSort` in the API). Default: name. */
export type MemberSortField = 'name' | 'email' | 'role' | 'joined_at'
export const MEMBER_SORT_FIELDS: readonly MemberSortField[] = ['name', 'email', 'role', 'joined_at']

/** A page of members, optionally filtered by email or name. */
export type MembersRequest = ListRequest<MemberSortField>

/** Members of the active organization (`X-Organization-Id`). Writes require admin or superadmin. */
export const membersService = {
  /** One page of members (by name unless `request.sort` says otherwise). */
  /** One page of members, each with the teams it belongs to. */
  getMembers: async (request: MembersRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<MemberDetailDto>>('/members', {
        params: toListParams(request),
        signal,
      }),
      toMemberDetail,
    ),

  /** A member and the teams it belongs to. 404 if it is not a member of the organization. */
  getMember: async (userId: string, signal?: AbortSignal): Promise<MemberDetail> =>
    toMemberDetail(await domainApiClient.get<MemberDetailDto>(`/members/${userId}`, { signal })),

  /** KPIs over every member of the organization (not just one page). */
  getStats: async (signal?: AbortSignal): Promise<MemberStats> =>
    toMemberStats(await domainApiClient.get<MemberStatsDto>('/members/stats', { signal })),

  addMember: async ({ email, role, fullName, password, isSuperadmin }: AddMemberInput) =>
    toMember(
      await domainApiClient.post<MemberDto>('/members', {
        email,
        role,
        full_name: fullName || null,
        password: password || null,
        is_superadmin: isSuperadmin ?? false,
      }),
    ),

  changeRole: async (userId: string, role: OrganizationRole) =>
    toMember(await domainApiClient.patch<MemberDto>(`/members/${userId}`, { role })),

  /**
   * Changes the role and/or the display name of a member, all or nothing (only what is
   * sent changes; a blank name clears it). The name is the one of the user's account, so it
   * also changes in their other organizations; the email is not editable.
   */
  updateMember: async (userId: string, changes: MemberChanges) =>
    toMember(
      await domainApiClient.patch<MemberDto>(`/members/${userId}`, {
        role: changes.role,
        full_name: changes.fullName,
      }),
    ),

  /** Removes the user from the organization and its teams. The account is kept. */
  removeMember: (userId: string) => domainApiClient.delete<void>(`/members/${userId}`),
}

/**
 * `POST /members` answered "no user with that email": the account must be created,
 * so the request has to include a password. (Field validation errors are a list.)
 */
export function isUnknownUserError(error: unknown) {
  if (!(error instanceof ApiError) || error.status !== 422) return false
  const body = error.body as { detail?: unknown } | undefined
  return typeof body?.detail === 'string'
}
