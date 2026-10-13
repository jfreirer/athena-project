import { useMutation, useQueryClient } from '@tanstack/react-query'

import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

/** Superadmin only. */
export function useCreateOrganization() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: organizationsService.createOrganization,
    // The organization form dialog shows its own errors
    meta: { inlineErrors: true },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
  })
}
