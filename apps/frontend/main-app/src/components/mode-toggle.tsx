import { MoonIcon, SunIcon } from "@phosphor-icons/react"
import { useTheme } from "@/hooks/use-theme"
import { Button } from "@/components/ui/button"
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

interface ModeToggleProps {
  variant?: "sidebar" | "header"
}

export function ModeToggle({ variant = "sidebar" }: ModeToggleProps) {
  const { theme, toggleTheme } = useTheme()
  const isDark = theme === "dark"
  const label = isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"

  if (variant === "header") {
    return (
      <Button
        variant="ghost"
        size="icon-lg"
        onClick={toggleTheme}
        aria-label={label}
        title={label}
      >
        {isDark ? <SunIcon /> : <MoonIcon />}
      </Button>
    )
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton onClick={toggleTheme} tooltip={label}>
          {isDark ? (
            <SunIcon data-icon="inline-start" />
          ) : (
            <MoonIcon data-icon="inline-start" />
          )}
          <span>{isDark ? "Modo claro" : "Modo oscuro"}</span>
        </SidebarMenuButton>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
