import { createFileRoute, redirect } from '@tanstack/react-router'

import { AppLayout } from '@/components/layouts/app-layout'
import { currentUserQueryOptions } from '@/hooks/queries/auth/current-user.query'
import { useSessionGuard } from '@/hooks/use-session-guard'
import { sanitizeRedirect } from '@/lib/auth/redirect'
import { clearCredentials } from '@/lib/auth/session'
import { getToken, isTokenValid } from '@/lib/auth/token-storage'
import { ApiError } from '@/lib/http/api-error'
import { authService } from '@/services/auth/auth.service'

/**
 * Pathless layout that protects every child route: no valid session, no access.
 */
export const Route = createFileRoute('/_authenticated')({
  beforeLoad: async ({ context, location }) => {
    const loginRedirect = () =>
      redirect({
        to: '/login',
        search: { redirect: sanitizeRedirect(location.href) },
        replace: true,
      })

    if (!isTokenValid(getToken())) {
      clearCredentials()
      throw loginRedirect()
    }

    try {
      // Validates the token against the API (signature, revoked/disabled user) and caches the user.
      const user = await context.queryClient.ensureQueryData({
        ...currentUserQueryOptions(),
        // This guard handles its own 401 instead of the global handler.
        queryFn: ({ signal }) =>
          authService.getCurrentUser({ signal, skipUnauthorizedHandler: true }),
      })
      return { user }
    } catch (error) {
      // 401: invalid/expired token. 400: "Inactive user" (disabled account).
      if (error instanceof ApiError && (error.status === 401 || error.status === 400)) {
        clearCredentials()
        throw loginRedirect()
      }
      throw error
    }
  },
  component: AuthenticatedLayout,
})

function AuthenticatedLayout() {
  useSessionGuard()
  return <AppLayout />
}
