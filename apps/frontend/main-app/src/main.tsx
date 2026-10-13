import { StrictMode, type ComponentType } from 'react'
import { createRoot } from 'react-dom/client'
import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider, createRouter } from '@tanstack/react-router'

import './index.css'
import { Toaster, toast } from '@/components/ui/toast'
import { TooltipProvider } from '@/components/ui/tooltip'
import { endSession } from '@/lib/auth/session'
import { getToken } from '@/lib/auth/token-storage'
import { ApiError } from '@/lib/http/api-error'
import { getErrorMessage, type ErrorMessages } from '@/lib/http/error-message'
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
  // Failed mutations are reported with a toast (403 included), unless the caller shows the
  // error itself (`meta.inlineErrors`, e.g. forms inside a dialog). 401 ends the session instead.
  mutationCache: new MutationCache({
    onError: (error, _variables, _context, mutation) => {
      if (mutation.meta?.inlineErrors) return
      if (error instanceof ApiError && error.status === 401) return
      toast.add({
        type: 'error',
        title: 'No se pudo completar la acción',
        description: getErrorMessage(error, mutation.meta?.errorMessages),
      })
    },
  }),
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
    /**
     * Label shown in the header breadcrumb for this route. A component renders a
     * dynamic label (e.g. the name of the team being viewed).
     */
    breadcrumb?: string | ComponentType
  }
}

declare module '@tanstack/react-query' {
  interface Register {
    mutationMeta: {
      /** Messages by HTTP status for the global error toast. */
      errorMessages?: ErrorMessages
      /** The caller shows the error itself: no global toast. */
      inlineErrors?: boolean
    }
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
      <TooltipProvider>
        <Toaster>
          <RouterProvider router={router} />
        </Toaster>
      </TooltipProvider>
    </QueryClientProvider>
  </StrictMode>,
)
