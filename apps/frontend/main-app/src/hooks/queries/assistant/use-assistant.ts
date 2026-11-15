import { useMutation } from '@tanstack/react-query'

import { assistantService } from '@/services/assistant/assistant.service'

/** Question to the assistant (nothing is stored): there is nothing to cache or invalidate. */
export function useQueryAssistant() {
  return useMutation({
    mutationFn: assistantService.query,
    meta: { inlineErrors: true },
  })
}
