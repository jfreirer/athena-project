import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { tasksKeys } from '@/hooks/queries/tasks/tasks.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { bugResolutionService } from '@/services/bug-resolution/bug-resolution.service'
import {
  isInProgress,
  type Suggestion,
  type SuggestionRating,
} from '@/services/bug-resolution/bug-resolution.types'

const suggestionsKey = (organizationId: string | null, projectId: string, number: number) =>
  [...tasksKeys.detail(organizationId, projectId, number), 'resolution-suggestions'] as const

/**
 * Proposals asked for a bug, newest first. While the newest one is being generated
 * (by the worker of rag-api) the list is polled every 2 seconds.
 */
export function useResolutionSuggestions(
  projectId: string,
  number: number,
  options?: { enabled?: boolean },
) {
  const organizationId = useActiveOrganizationId()
  return useQuery({
    queryKey: suggestionsKey(organizationId, projectId, number),
    queryFn: () => bugResolutionService.list(projectId, number),
    enabled: !!organizationId && (options?.enabled ?? true),
    refetchInterval: (query) => {
      const latest = query.state.data?.[0]
      return latest && isInProgress(latest) ? 2000 : false
    },
  })
}

function useSetSuggestion(projectId: string, number: number) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return (suggestion: Suggestion) =>
    queryClient.setQueryData<Suggestion[]>(
      suggestionsKey(organizationId, projectId, number),
      (current = []) => [suggestion, ...current.filter((item) => item.id !== suggestion.id)].sort(
        (a, b) => b.createdAt.localeCompare(a.createdAt),
      ),
    )
}

export function useRequestSuggestion(projectId: string, number: number) {
  const setSuggestion = useSetSuggestion(projectId, number)
  return useMutation({
    mutationFn: (force: boolean) => bugResolutionService.request(projectId, number, force),
    meta: { inlineErrors: true },
    onSuccess: setSuggestion,
  })
}

export function useRateSuggestion(projectId: string, number: number) {
  const setSuggestion = useSetSuggestion(projectId, number)
  return useMutation({
    mutationFn: ({ id, rating }: { id: string; rating: SuggestionRating }) =>
      bugResolutionService.rate(projectId, number, id, rating),
    onSuccess: setSuggestion,
  })
}
