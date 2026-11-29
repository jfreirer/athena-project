import type { QueryClient } from '@tanstack/react-query'
import type { RegisteredRouter } from '@tanstack/react-router'

import { setActiveOrganizationId } from '@/lib/organizations/active-organization'
import { sanitizeRedirect } from './redirect'
import { clearToken } from './token-storage'

/** Removes every client-side credential (token and tenant selection). */
export function clearCredentials() {
  clearToken()
  setActiveOrganizationId(null)
}

interface EndSessionOptions {
  router: RegisteredRouter
  queryClient: QueryClient
  /** Keep the current location as `?redirect=` so the user returns there after logging in. */
  preserveLocation?: boolean
}

/**
 * Ends the session: clears credentials, navigates to `/login` and then drops all cached
 * server data (after navigating, so mounted protected views don't refetch without a token).
 */
export async function endSession({ router, queryClient, preserveLocation = false }: EndSessionOptions) {
  const redirect = preserveLocation ? sanitizeRedirect(router.state.location.href) : undefined
  clearCredentials()
  // Requests still in flight belong to the ended session: stop them, and the polling with them
  await queryClient.cancelQueries()
  // Not awaited: a navigation that waits on pending work must not keep the session from ending
  void router.navigate({ to: '/login', search: { redirect }, replace: true })
  queryClient.clear()
}
