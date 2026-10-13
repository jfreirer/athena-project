import { useEffect, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'

import {
  getToken,
  getTokenRemainingMs,
  isTokenValid,
  subscribeToTokenChangesFromOtherTabs,
} from '@/lib/auth/token-storage'
import { useLogout } from '@/hooks/queries/auth/use-logout'

/** `setTimeout` overflows above ~24.8 days. */
const MAX_TIMEOUT_MS = 2_147_483_647

/**
 * Keeps the client session in sync while inside the protected area:
 * - Logs out when the access token expires (the API has no refresh token).
 * - Follows logins/logouts performed in other tabs.
 */
export function useSessionGuard() {
  const router = useRouter()
  const queryClient = useQueryClient()
  const logout = useLogout()
  const [token, setTokenState] = useState(getToken)

  useEffect(() => {
    if (!isTokenValid(token)) {
      void logout({ preserveLocation: true })
      return
    }
    const remaining = getTokenRemainingMs(token) ?? 0
    const timeout = setTimeout(
      () => void logout({ preserveLocation: true }),
      Math.min(remaining, MAX_TIMEOUT_MS),
    )
    return () => clearTimeout(timeout)
  }, [token, logout])

  useEffect(
    () =>
      subscribeToTokenChangesFromOtherTabs((nextToken) => {
        setTokenState(nextToken)
        if (isTokenValid(nextToken)) {
          // Possibly a different user logged in elsewhere: refresh everything.
          void queryClient.resetQueries()
          void router.invalidate()
        }
      }),
    [queryClient, router],
  )
}
