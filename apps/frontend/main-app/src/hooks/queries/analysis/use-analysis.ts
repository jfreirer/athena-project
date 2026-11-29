import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { analysisService } from '@/services/analysis/analysis.service'
import type { TimeRange } from '@/services/time/time.types'

/** Flow, estimates and backlog of a project in a period. */
export function useAnalysis(projectId: string, range: TimeRange) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: ['analysis', organizationId, projectId, range.from ?? null, range.to ?? null],
    queryFn: ({ signal }) => analysisService.get(projectId, range, signal),
    enabled: !!organizationId,
    placeholderData: keepPreviousData,
  })
}
