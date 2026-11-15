import { useQuery } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { searchService } from '@/services/search/search.service'
import type { SemanticSourceType } from '@/services/search/search.types'

const searchKeys = {
  all: (organizationId: string | null) => ['organizations', organizationId, 'semantic-search'] as const,
  query: (
    organizationId: string | null,
    query: string,
    projectId: string | null,
    sourceType: SemanticSourceType | 'all',
    limit: number,
  ) => [...searchKeys.all(organizationId), query, projectId, sourceType, limit] as const,
}

export interface SemanticSearchQuery {
  query: string
  projectId: string | null
  sourceType: SemanticSourceType | 'all'
  limit: number
}

export function useSemanticSearch(input: SemanticSearchQuery) {
  const organizationId = useActiveOrganizationId()
  const query = input.query.trim()

  return useQuery({
    queryKey: searchKeys.query(organizationId, query, input.projectId, input.sourceType, input.limit),
    queryFn: () =>
      searchService.semantic({
        query,
        projectId: input.projectId,
        sourceTypes: input.sourceType === 'all' ? undefined : [input.sourceType],
        limit: input.limit,
      }),
    enabled: query.length > 0,
  })
}
