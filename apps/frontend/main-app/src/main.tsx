import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createRouter } from '@tanstack/react-router'

import './index.css'
import { endSession } from '@/lib/auth/session'
import { getToken } from '@/lib/auth/token-storage'
import { ApiError } from '@/lib/http/api-error'
import { setUnauthorizedHandler } from '@/lib/http/unauthorized'
import { routeTree } from './routeTree.gen'

/** Errors that won't succeed on retry (bad request, auth, permissions, not found, validation). */
const NON_RETRYABLE_STATUSES = new Set([400, 401, 403, 404, 422])

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failureCount, error) =>
        !(error instanceof ApiError && NON_RETRYABLE_STATUSES.has(error.status)) && failureCount < 3,
    },
  },
})

const router = createRouter({
  routeTree,
  context: { queryClient },
  defaultPreload: 'intent',
  // Let TanStack Query decide data freshness.
  defaultPreloadStaleTime: 0,
  scrollRestoration: true,
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
  interface StaticDataRouteOption {
    /** Label shown in the header breadcrumb for this route. */
    breadcrumb?: string
  }
}

// Any authenticated request rejected with 401 ends the session and sends the user to /login.
setUnauthorizedHandler(() => {
  // Already ended (e.g. several requests failing at once).
  if (!getToken()) return
  void endSession({ router, queryClient, preserveLocation: true })
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
