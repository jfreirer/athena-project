import { createFileRoute, redirect } from '@tanstack/react-router'

import { sanitizeRedirect } from '@/lib/auth/redirect'
import { getToken, isTokenValid } from '@/lib/auth/token-storage'
import { LoginPage } from '@/pages/login/login-page'

interface LoginSearch {
  redirect?: string
}

export const Route = createFileRoute('/login')({
  validateSearch: (search: Record<string, unknown>): LoginSearch => ({
    redirect: sanitizeRedirect(search.redirect),
  }),
  beforeLoad: ({ search }) => {
    if (isTokenValid(getToken())) {
      throw redirect({ href: search.redirect ?? '/', replace: true })
    }
  },
  component: LoginRoute,
})

function LoginRoute() {
  const { redirect } = Route.useSearch()
  return <LoginPage redirectTo={redirect ?? '/'} />
}
