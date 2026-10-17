import { useMutation, useQueryClient } from '@tanstack/react-query'

import { organizationsService } from '@/services/organizations/organizations.service'
import { organizationsKeys } from './organizations.keys'

/** Superadmin only. */
export function useDeleteOrganization() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: organizationsService.deleteOrganization,
    meta: {
      errorMessages: {
        409: 'La organización todavía tiene usuarios o datos. Elimínalos antes de borrarla.',
      },
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
  })
}
