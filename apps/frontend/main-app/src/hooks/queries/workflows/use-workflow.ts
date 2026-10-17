import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { workflowsService } from '@/services/workflows/workflows.service'
import { workflowsKeys } from './workflows.keys'

/** Statuses (in board order) and allowed transitions of a project. */
export function useWorkflow(projectId: string) {
  const organizationId = useActiveOrganizationId()

  return useQuery({
    queryKey: workflowsKeys.detail(organizationId, projectId),
    queryFn: ({ signal }) => workflowsService.getWorkflow(projectId, signal),
    enabled: !!organizationId,
  })
}
