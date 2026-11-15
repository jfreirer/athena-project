import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { settingsService } from '@/services/settings/settings.service'
import type { SettingsUpdateInput } from '@/services/settings/settings.types'

/** Platform-wide: it does not depend on the active organization. */
const settingsKey = ['platform', 'settings'] as const

export function useSettings() {
  return useQuery({
    queryKey: settingsKey,
    queryFn: ({ signal }) => settingsService.get(signal),
  })
}

export function useUpdateSettings() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: SettingsUpdateInput) => settingsService.update(input),
    meta: { inlineErrors: true },
    onSuccess: (settings) => queryClient.setQueryData(settingsKey, settings),
  })
}
