import { MoonIcon, SunIcon } from "lucide-react"
import { useTheme } from "@/hooks/use-theme"
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

export function ModeToggle() {
  const { theme, toggleTheme } = useTheme()
  const isDark = theme === "dark"

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton onClick={toggleTheme} tooltip={isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"}>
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
