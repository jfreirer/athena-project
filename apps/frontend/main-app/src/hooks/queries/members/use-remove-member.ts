import { useMutation, useQueryClient } from '@tanstack/react-query'

import { organizationsKeys } from '@/hooks/queries/organizations/organizations.keys'
import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { teamsKeys } from '@/hooks/queries/teams/teams.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { membersService } from '@/services/members/members.service'
import { membersKeys } from './members.keys'

export function useRemoveMember() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()

  return useMutation({
    mutationFn: (userId: string) => membersService.removeMember(userId),
    meta: {
      errorMessages: {
        404: 'Ese usuario ya no pertenece a la organización.',
        409: 'La organización debe tener al menos un administrador.',
      },
    },
    onSuccess: (_, userId) => {
      // The removed member's detail would now answer 404: don't refetch it (its page
      // navigates away), just drop it once nothing shows it
      const removedDetail = membersKeys.detail(organizationId, userId)
      queryClient.removeQueries({ queryKey: removedDetail, exact: true, type: 'inactive' })

      return Promise.all([
        queryClient.invalidateQueries({
          queryKey: membersKeys.all,
          predicate: ({ queryKey }) =>
            JSON.stringify(queryKey) !== JSON.stringify(removedDetail),
        }),
        // Members without team, team sizes and team member lists change too
        queryClient.invalidateQueries({ queryKey: teamsKeys.all }),
        // Leaving the organization also removes the user from its projects
        queryClient.invalidateQueries({ queryKey: projectsKeys.all }),
        // The current user may have left the organization
        queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
      ])
    },
  })
}
