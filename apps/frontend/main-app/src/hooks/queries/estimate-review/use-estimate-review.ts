import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { estimateReviewService } from '@/services/estimate-review/estimate-review.service'

export function useTaskEstimateReview(projectId: string, taskId: string, enabled: boolean) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: ['estimate-review', 'task', organizationId, projectId, taskId],
    queryFn: () => estimateReviewService.task(projectId, taskId),
    enabled,
    staleTime: 60_000,
    retry: false,
  })
}

export function useProjectEstimateReview(projectId: string) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: ['estimate-review', 'project', organizationId, projectId],
    queryFn: () => estimateReviewService.project(projectId),
    staleTime: 5 * 60_000,
    retry: false,
  })
}
