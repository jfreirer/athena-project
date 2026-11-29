import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { relatedService } from '@/services/related/related.service'

export function useRelatedItems(projectId: string, taskId: string) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: ['related-items', organizationId, projectId, taskId],
    queryFn: () => relatedService.get(projectId, taskId),
    staleTime: 60_000,
    retry: false,
  })
}
