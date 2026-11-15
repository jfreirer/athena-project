import { useMutation, useQueryClient } from '@tanstack/react-query'

import { authKeys } from '@/hooks/queries/auth/auth.keys'
import { homeKeys } from '@/hooks/queries/home/home.keys'
import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { teamsKeys } from '@/hooks/queries/teams/teams.keys'
import { organizationsKeys } from '@/hooks/queries/organizations/organizations.keys'
import { membersService } from '@/services/members/members.service'
import type { MemberChanges } from '@/services/members/members.types'
import { membersKeys } from './members.keys'

/**
 * Edits the name and/or the role of a member of the active organization (organization
 * admin or superadmin). Errors are shown by the form.
 */
export function useUpdateMember() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ userId, changes }: { userId: string; changes: MemberChanges }) =>
      membersService.updateMember(userId, changes),
    meta: { inlineErrors: true },
    // The name is shown everywhere the person appears (assignees, comments, teams, the
    // header) and a role change moves permissions: the user's own, and what projects they see
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: membersKeys.all }),
        queryClient.invalidateQueries({ queryKey: authKeys.all }),
        queryClient.invalidateQueries({ queryKey: organizationsKeys.all }),
        queryClient.invalidateQueries({ queryKey: projectsKeys.all }),
        queryClient.invalidateQueries({ queryKey: teamsKeys.all }),
        queryClient.invalidateQueries({ queryKey: homeKeys.all }),
      ]),
  })
}
