import { useMutation, useQueryClient } from '@tanstack/react-query'

import { organizationsKeys } from '@/hooks/queries/organizations/organizations.keys'
import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { membersService } from '@/services/members/members.service'
import type { OrganizationRole } from '@/services/organizations/organizations.types'
import { membersKeys } from './members.keys'

export function useChangeMemberRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ userId, role }: { userId: string; role: OrganizationRole }) =>
      membersService.changeRole(userId, role),
    meta: {
      errorMessages: {
        404: 'Ese usuario ya no pertenece a la organización.',
        409: 'La organización debe tener al menos un administrador.',
      },
    },
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: membersKeys.all }),
        // The current user may have changed its own role (and permissions)
        queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
        // Organization admins see every project; members only their own
        queryClient.invalidateQueries({ queryKey: projectsKeys.all }),
      ]),
  })
}
