import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { indexingService } from '@/services/indexing/indexing.service'
import type {
  ExclusionScope,
  IndexItemsRequest,
  IndexOverview,
  IndexSourceType,
} from '@/services/indexing/indexing.types'

const indexingKeys = {
  all: (organizationId: string | null) => ['organizations', organizationId, 'indexing'] as const,
  overview: (organizationId: string | null) =>
    [...indexingKeys.all(organizationId), 'overview'] as const,
  items: (organizationId: string | null, request: IndexItemsRequest) =>
    [...indexingKeys.all(organizationId), 'items', request] as const,
}

/** While jobs are queued the numbers change on their own: refresh every 5 s. */
const POLL_MS = 5000
const hasQueue = (overview: IndexOverview | undefined) =>
  !!overview && overview.pendingJobs > 0

export function useIndexOverview() {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: indexingKeys.overview(organizationId),
    queryFn: ({ signal }) => indexingService.overview(signal),
    enabled: !!organizationId,
    refetchInterval: (query) => (hasQueue(query.state.data) ? POLL_MS : false),
  })
}

export function useIndexItems(request: IndexItemsRequest, polling: boolean) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: indexingKeys.items(organizationId, request),
    queryFn: ({ signal }) => indexingService.items(request, signal),
    enabled: !!organizationId,
    // Keep the rows on screen while the next page or filter loads
    placeholderData: keepPreviousData,
    refetchInterval: polling ? POLL_MS : false,
  })
}

/** Every action changes the counters and the rows: refresh everything of the organization. */
function useRefreshIndexing() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: indexingKeys.all(organizationId) }),
      // Documents show whether they are excluded
      queryClient.invalidateQueries({ queryKey: ['organizations', organizationId, 'documents'] }),
    ])
}

export function useReindexItem() {
  const refresh = useRefreshIndexing()
  return useMutation({
    mutationFn: ({ sourceType, itemId }: { sourceType: IndexSourceType; itemId: string }) =>
      indexingService.reindex(sourceType, itemId),
    onSuccess: refresh,
  })
}

export function useReindexMany() {
  const refresh = useRefreshIndexing()
  return useMutation({
    mutationFn: (items: { sourceType: IndexSourceType; id: string }[]) =>
      indexingService.reindexMany(items),
    onSuccess: refresh,
  })
}

export function useReindexPending() {
  const refresh = useRefreshIndexing()
  return useMutation({
    mutationFn: (sourceType?: IndexSourceType) => indexingService.reindexPending(sourceType),
    onSuccess: refresh,
  })
}

export function useExcludeFromIndex() {
  const refresh = useRefreshIndexing()
  return useMutation({
    mutationFn: ({ scope, sourceId }: { scope: ExclusionScope; sourceId: string }) =>
      indexingService.exclude(scope, sourceId),
    onSuccess: refresh,
  })
}

export function useIncludeInIndex() {
  const refresh = useRefreshIndexing()
  return useMutation({
    mutationFn: ({ scope, sourceId }: { scope: ExclusionScope; sourceId: string }) =>
      indexingService.include(scope, sourceId),
    onSuccess: refresh,
  })
}
