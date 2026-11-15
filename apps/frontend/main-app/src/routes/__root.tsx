import type { QueryClient } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { Link, Outlet, createRootRouteWithContext } from '@tanstack/react-router'
import { TanStackRouterDevtools } from '@tanstack/react-router-devtools'

import { Button } from '@/components/ui/button'

export interface RouterContext {
  queryClient: QueryClient
}

export const Route = createRootRouteWithContext<RouterContext>()({
  component: RootLayout,
  notFoundComponent: NotFound,
})

function RootLayout() {
  return (
    <>
      <Outlet />
      {import.meta.env.DEV && (
        <>
          {/* Bottom-center, side by side: Query button on the left of the midpoint,
              Router button on the right */}
          <div className="fixed bottom-3 left-1/2 z-[99999] mr-1 -translate-x-full">
            <ReactQueryDevtools initialIsOpen={false} buttonPosition="relative" />
          </div>
          <TanStackRouterDevtools
            position="bottom-left"
            toggleButtonProps={{ style: { left: "calc(50% + 0.25rem)", right: "auto" } }}
          />
        </>
      )}
    </>
  )
}

function NotFound() {
  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-2xl font-semibold">Página no encontrada</h1>
      <p className="text-sm text-muted-foreground">La página que buscas no existe.</p>
      <Button nativeButton={false} render={<Link to="/" />}>Volver al inicio</Button>
    </div>
  )
}
