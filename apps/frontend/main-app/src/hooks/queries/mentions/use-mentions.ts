import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { mentionsService } from '@/services/mentions/mentions.service'

export function useTaskMentions(projectId: string, taskId: string, enabled = true) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: ['task-mentions', organizationId, projectId, taskId],
    queryFn: () => mentionsService.list(projectId, taskId),
    enabled,
    staleTime: 60_000,
    retry: false,
  })
}
