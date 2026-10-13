import { useMutation, useQueryClient } from '@tanstack/react-query'

import { teamsKeys } from '@/hooks/queries/teams/teams.keys'
import { membersService } from '@/services/members/members.service'
import { membersKeys } from './members.keys'

export function useAddMember() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: membersService.addMember,
    // The add member dialog shows its own errors
    meta: { inlineErrors: true },
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: membersKeys.all }),
        // The new member has no team yet: "members without team" changes
        queryClient.invalidateQueries({ queryKey: teamsKeys.all }),
      ]),
  })
}
