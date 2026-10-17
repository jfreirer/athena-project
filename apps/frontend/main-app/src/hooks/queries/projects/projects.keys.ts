import type { ProjectsRequest } from '@/services/projects/projects.service'

/** Every key includes the organization id, so switching never shows another tenant's data. */
export const projectsKeys = {
  all: ['projects'] as const,
  lists: () => [...projectsKeys.all, 'list'] as const,
  list: (
    organizationId: string | null,
    { page, pageSize, search = '', sort, order }: ProjectsRequest,
  ) => [...projectsKeys.lists(), organizationId, page, pageSize, search, sort, order] as const,
  details: () => [...projectsKeys.all, 'detail'] as const,
  /** A project and everything below it (its members). */
  detail: (organizationId: string | null, projectId: string) =>
    [...projectsKeys.details(), organizationId, projectId] as const,
  members: (organizationId: string | null, projectId: string) =>
    [...projectsKeys.detail(organizationId, projectId), 'members'] as const,
}
