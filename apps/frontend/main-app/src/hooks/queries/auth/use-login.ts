import { useMutation, useQueryClient } from '@tanstack/react-query'

import { clearToken, setToken } from '@/lib/auth/token-storage'
import { authService } from '@/services/auth/auth.service'
import type { LoginCredentials } from '@/services/auth/auth.types'
import { authKeys } from './auth.keys'

export function useLogin() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (credentials: LoginCredentials) => {
      const { access_token } = await authService.login(credentials)

      // Drop any data cached for a previous session before storing the new token.
      queryClient.removeQueries()
      setToken(access_token)

      try {
        const user = await authService.getCurrentUser({ skipUnauthorizedHandler: true })
        queryClient.setQueryData(authKeys.currentUser(), user)
        return user
      } catch (error) {
        clearToken()
        throw error
      }
    },
  })
}
