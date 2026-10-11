import { useEffect } from "react"
import { useNavigate } from "@tanstack/react-router"
import { GalleryVerticalEndIcon } from "lucide-react"

import { LoginForm } from "@/components/login-form"
import { ModeToggle } from "@/components/mode-toggle"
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
    <div className="relative flex min-h-svh flex-col items-center justify-center gap-6 bg-muted p-6 md:p-10">
      <div className="absolute top-4 right-4">
        <ModeToggle variant="header" />
      </div>
      <div className="flex w-full max-w-sm flex-col gap-6">
        <div className="flex items-center gap-2 self-center font-medium">
          <div className="flex size-6 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <GalleryVerticalEndIcon className="size-4" />
          </div>
          Athena Nexus
        </div>
        <LoginForm redirectTo={redirectTo} />
      </div>
    </div>
  )
}
