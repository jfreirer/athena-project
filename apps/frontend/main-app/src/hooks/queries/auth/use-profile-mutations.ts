import { useMutation, useQueryClient } from '@tanstack/react-query'

import { membersKeys } from '@/hooks/queries/members/members.keys'
import { teamsKeys } from '@/hooks/queries/teams/teams.keys'
import { authService } from '@/services/auth/auth.service'
import { authKeys } from './auth.keys'

/** The current user edits its own name/email. The forms show their own errors. */
export function useUpdateProfile() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: authService.updateProfile,
    meta: { inlineErrors: true },
    onSuccess: (user) => {
      queryClient.setQueryData(authKeys.currentUser(), user)
      // The name/email also appear in the user and team member lists
      return Promise.all([
        queryClient.invalidateQueries({ queryKey: membersKeys.all }),
        queryClient.invalidateQueries({ queryKey: teamsKeys.details() }),
      ])
    },
  })
}

export function useChangePassword() {
  return useMutation({
    mutationFn: authService.changePassword,
    meta: { inlineErrors: true },
  })
}
