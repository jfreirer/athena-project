import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import type { TasksRequest } from '@/services/tasks/tasks.types'

/**
 * Nested under the project's detail key: invalidating or removing a project (e.g.
 * when its members change, or it is deleted) also covers its tasks.
 */
export const tasksKeys = {
  all: (organizationId: string | null, projectId: string) =>
    [...projectsKeys.detail(organizationId, projectId), 'tasks'] as const,
  lists: (organizationId: string | null, projectId: string) =>
    [...tasksKeys.all(organizationId, projectId), 'list'] as const,
  list: (organizationId: string | null, projectId: string, request: TasksRequest) =>
    [...tasksKeys.lists(organizationId, projectId), request] as const,
  details: (organizationId: string | null, projectId: string) =>
    [...tasksKeys.all(organizationId, projectId), 'detail'] as const,
  detail: (organizationId: string | null, projectId: string, number: number) =>
    [...tasksKeys.details(organizationId, projectId), number] as const,
}
