import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { tasksService } from '@/services/tasks/tasks.service'
import type { TasksRequest } from '@/services/tasks/tasks.types'
import { tasksKeys } from './tasks.keys'

/** One page of tasks of a project of the active organization. */
export function useTasks(
  projectId: string,
  request: TasksRequest,
  options?: { enabled?: boolean },
) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: tasksKeys.list(organizationId, projectId, request),
    queryFn: ({ signal }) => tasksService.getTasks(projectId, request, signal),
    enabled: !!organizationId && (options?.enabled ?? true),
    // Keep the results on screen while a filter changes. The key includes the
    // organization and the project, so this never mixes tenants or projects
    // (switching organization leaves the project page)
    placeholderData: keepPreviousData,
  })
}
