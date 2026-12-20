import { useEffect } from "react"
import { useNavigate } from "@tanstack/react-router"

import { LoginForm } from "@/components/login-form"
import { TypedWordmark } from "@/components/typed-wordmark"
import { isTokenValid, subscribeToTokenChangesFromOtherTabs } from "@/lib/auth/token-storage"

interface LoginPageProps {
  redirectTo: string
}

export function LoginPage({ redirectTo }: LoginPageProps) {
  const navigate = useNavigate()

  // If the user logs in from another tab, follow along.
  useEffect(
    () =>
      subscribeToTokenChangesFromOtherTabs((token) => {
        if (isTokenValid(token)) void navigate({ href: redirectTo, replace: true })
      }),
    [navigate, redirectTo],
  )

  return (
    <div className="flex min-h-svh flex-col items-center bg-muted p-6 md:p-10">
      <header className="w-full max-w-sm md:max-w-4xl">
        <TypedWordmark subtitle="Conocimiento e inteligencia para gestionar tus proyectos" />
      </header>
      <div className="flex w-full flex-1 items-center justify-center py-6">
        <div className="w-full max-w-sm md:max-w-4xl">
          <LoginForm redirectTo={redirectTo} />
        </div>
      </div>
    </div>
  )
}
