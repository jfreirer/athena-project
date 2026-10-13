import { useMutation, useQueryClient } from '@tanstack/react-query'

import { organizationsService } from '@/services/organizations/organizations.service'
import type { OrganizationInput } from '@/services/organizations/organizations.types'
import { organizationsKeys } from './organizations.keys'

/** Admin of the organization or superadmin. */
export function useUpdateOrganization() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ organizationId, input }: { organizationId: string; input: Partial<OrganizationInput> }) =>
      organizationsService.updateOrganization(organizationId, input),
    // The organization form dialog shows its own errors
    meta: { inlineErrors: true },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
  })
}
