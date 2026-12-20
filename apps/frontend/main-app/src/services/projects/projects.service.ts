import { ApiError } from '@/lib/http/api-error'
import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toListParams, toPage, type ListRequest, type PageDto } from '@/lib/http/pagination'
import type {
  Project,
  ProjectCreateInput,
  ProjectDto,
  ProjectMember,
  ProjectMemberDto,
  ProjectRole,
  ProjectSummary,
  ProjectSummaryDto,
  ProjectUpdateInput,
} from './projects.types'

function toProject(dto: ProjectDto): Project {
  return {
    id: dto.project_id,
    key: dto.key,
    name: dto.name,
    description: dto.description,
    role: dto.role,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

function toProjectSummary(dto: ProjectSummaryDto): ProjectSummary {
  return { ...toProject(dto), memberCount: dto.member_count }
}

function toProjectMember(dto: ProjectMemberDto): ProjectMember {
  return {
    id: dto.user_id,
    email: dto.email,
    fullName: dto.full_name,
    role: dto.role,
    addedAt: dto.added_at,
    teams: dto.teams.map((team) => ({
      id: team.team_id,
      name: team.name,
      description: team.description,
      addedAt: team.added_at,
    })),
  }
}

/** Fields the project list can be sorted by (`ProjectSort` in the API). Default: name. */
export type ProjectSortField = 'name' | 'key' | 'member_count' | 'created_at'
export const PROJECT_SORT_FIELDS: readonly ProjectSortField[] = [
  'name',
  'key',
  'member_count',
  'created_at',
]

/** A page of projects, optionally filtered by name, key or description. */
export type ProjectsRequest = ListRequest<ProjectSortField>

/**
 * Projects of the active organization (`X-Organization-Id`).
 *
 * Organization admins see and manage every project. Other members only see the
 * projects they belong to (any other answers 404) and manage them if they are
 * project admins. Creating and deleting projects: organization admin.
 */
export const projectsService = {
  /** One page of visible projects with members and the user's role (by name by default). */
  getProjects: async (request: ProjectsRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<ProjectSummaryDto>>('/projects', {
        params: toListParams(request),
        signal,
      }),
      toProjectSummary,
    ),

  getProject: async (projectId: string, signal?: AbortSignal) =>
    toProject(await domainApiClient.get<ProjectDto>(`/projects/${projectId}`, { signal })),

  /** The creator becomes the project's first admin. */
  createProject: async (input: ProjectCreateInput) =>
    toProject(await domainApiClient.post<ProjectDto>('/projects', input)),

  updateProject: async (projectId: string, input: ProjectUpdateInput) =>
    toProject(await domainApiClient.patch<ProjectDto>(`/projects/${projectId}`, input)),

  /** Also removes every membership of the project. */
  deleteProject: (projectId: string) => domainApiClient.delete<void>(`/projects/${projectId}`),

  /** Every member of the project, ordered by name. */
  getProjectMembers: async (projectId: string, signal?: AbortSignal) =>
    (
      await domainApiClient.get<ProjectMemberDto[]>(`/projects/${projectId}/members`, { signal })
    ).map(toProjectMember),

  /** The user must be a member of the organization. */
  addProjectMember: async (projectId: string, userId: string, role: ProjectRole) =>
    toProjectMember(
      await domainApiClient.post<ProjectMemberDto>(`/projects/${projectId}/members`, {
        user_id: userId,
        role,
      }),
    ),

  changeProjectMemberRole: async (projectId: string, userId: string, role: ProjectRole) =>
    toProjectMember(
      await domainApiClient.patch<ProjectMemberDto>(`/projects/${projectId}/members/${userId}`, {
        role,
      }),
    ),

  removeProjectMember: (projectId: string, userId: string) =>
    domainApiClient.delete<void>(`/projects/${projectId}/members/${userId}`),
}

/**
 * Which unique value of a new project collided (409): its key or its name.
 * The API reports both with 409 and tells them apart in `detail`.
 */
export function getProjectConflict(error: unknown): 'key' | 'name' | null {
  if (!(error instanceof ApiError) || error.status !== 409) return null
  const body = error.body as { detail?: unknown } | undefined
  if (typeof body?.detail !== 'string') return null
  return body.detail.includes('with key') ? 'key' : 'name'
}
