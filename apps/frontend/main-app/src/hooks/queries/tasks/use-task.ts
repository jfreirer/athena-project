import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { tasksService } from '@/services/tasks/tasks.service'
import { tasksKeys } from './tasks.keys'

/** A task of a project by its number (ATH-12 -> 12). 404 if it does not exist. */
export function useTask(projectId: string, number: number, options?: { enabled?: boolean }) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: tasksKeys.detail(organizationId, projectId, number),
    queryFn: ({ signal }) => tasksService.getTask(projectId, number, signal),
    enabled: !!organizationId && (options?.enabled ?? true),
  })
}
