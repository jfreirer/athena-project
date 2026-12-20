import { useMutation } from '@tanstack/react-query'

import { estimatesService } from '@/services/estimates/estimates.service'
import type { EstimateSuggestionInput } from '@/services/estimates/estimates.types'

/** On demand (a button), not a query: the draft changes while typing. */
export function useEstimateSuggestion(projectId: string) {
  return useMutation({
    mutationFn: (input: EstimateSuggestionInput) => estimatesService.suggest(projectId, input),
    // The popover shows the error itself
    meta: { inlineErrors: true },
  })
}
