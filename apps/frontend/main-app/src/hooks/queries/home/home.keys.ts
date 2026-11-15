import type { PageRequest } from '@/lib/http/pagination'
import type { HomeTasksRequest } from '@/services/home/home.types'

/**
 * Every key includes the organization id, so switching never shows another tenant's data.
 * `all` covers the whole home page: invalidate it when tasks, projects, comments or time change.
 */
export const homeKeys = {
  all: ['home'] as const,
  summary: (organizationId: string | null, today: string) =>
    [...homeKeys.all, organizationId, 'summary', today] as const,
  tasks: (organizationId: string | null, today: string, request: HomeTasksRequest) =>
    [...homeKeys.all, organizationId, 'tasks', today, request] as const,
  projects: (organizationId: string | null, request: PageRequest) =>
    [...homeKeys.all, organizationId, 'projects', request] as const,
  activity: (organizationId: string | null, request: PageRequest) =>
    [...homeKeys.all, organizationId, 'activity', request] as const,
}
