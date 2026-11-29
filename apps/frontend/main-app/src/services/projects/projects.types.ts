import type { MemberTeam, MemberTeamDto } from '@/services/members/members.types'

/** `ProjectRole` in the domain API. Hierarchy: admin > member > viewer. */
export type ProjectRole = 'admin' | 'member' | 'viewer'

/** `MyProjectRead` in the domain API: a project with the current user's role in it. */
export interface ProjectDto {
  project_id: string
  organization_id: string
  key: string
  name: string
  description: string | null
  created_by: string | null
  updated_by: string | null
  created_at: string
  updated_at: string
  /** Null: an organization admin (or superadmin) that is not a member of the project. */
  role: ProjectRole | null
}

/** `ProjectSummaryRead` in the domain API: a project in a listing. */
export interface ProjectSummaryDto extends ProjectDto {
  member_count: number
}

export interface Project {
  id: string
  /** Short uppercase code that prefixes the project's task identifiers (ATH-1). Immutable. */
  key: string
  name: string
  description: string | null
  /** Current user's role. Null: sees it as organization admin, without being a member. */
  role: ProjectRole | null
  createdAt: string
  updatedAt: string
}

export interface ProjectSummary extends Project {
  memberCount: number
}

/** Body of `POST /projects`. */
export interface ProjectCreateInput {
  key: string
  name: string
  /** Empty or null: no description. */
  description: string | null
}

/** Body of `PATCH /projects/{id}`. The key cannot be changed. */
export type ProjectUpdateInput = Partial<Omit<ProjectCreateInput, 'key'>>

/** `ProjectMemberRead` in the domain API. */
export interface ProjectMemberDto {
  user_id: string
  email: string
  full_name: string | null
  role: ProjectRole
  added_at: string
  added_by: string | null
  teams: MemberTeamDto[]
}

export interface ProjectMember {
  id: string
  email: string
  fullName: string | null
  role: ProjectRole
  addedAt: string
  /** Teams of the organization the member belongs to. */
  teams: MemberTeam[]
}
