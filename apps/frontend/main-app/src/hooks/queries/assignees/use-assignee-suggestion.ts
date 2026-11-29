import { useMutation } from '@tanstack/react-query'

import { assigneesService } from '@/services/assignees/assignees.service'
import type { AssigneeSuggestionInput } from '@/services/assignees/assignees.types'

/** On demand (a button), not a query: the draft changes while typing. */
export function useAssigneeSuggestion(projectId: string) {
  return useMutation({
    mutationFn: (input: AssigneeSuggestionInput) => assigneesService.suggest(projectId, input),
    // The popover shows the error itself
    meta: { inlineErrors: true },
  })
}
