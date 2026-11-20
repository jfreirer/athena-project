import { Link } from "@tanstack/react-router"
import { MoonIcon, RowsIcon, SignOutIcon, SunIcon, UserIcon } from "@phosphor-icons/react"

import { RoleBadge } from "@/components/role-badge"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useLogout } from "@/hooks/queries/auth/use-logout"
import { useDensity } from "@/hooks/use-density"
import { useTheme } from "@/hooks/use-theme"
import { getUserDisplayName, getUserInitials } from "@/services/auth/auth.mappers"

/** Avatar of the current user in the header: opens a menu with their profile and "log out". */
export function UserMenu() {
  const { data: user } = useCurrentUser()
  const logout = useLogout()
  const { theme, toggleTheme } = useTheme()
  const { density, toggleDensity } = useDensity()
  const name = getUserDisplayName(user)
  const initials = getUserInitials(user)

  return (
    <DropdownMenu>
      <Tooltip>
        <TooltipTrigger
          render={
            <DropdownMenuTrigger
              aria-label={`Menú de ${name}`}
              className="relative flex size-10 shrink-0 rounded-full outline-none focus-visible:ring-2 focus-visible:ring-ring/50 aria-expanded:ring-2 aria-expanded:ring-ring/30"
            />
          }
        >
          <Avatar size="lg" className="after:border-[1.5px] after:border-primary after:mix-blend-normal">
            <AvatarFallback>{initials}</AvatarFallback>
          </Avatar>
          {/* Hints that it opens a menu (profile, log out) */}
          <span
            aria-hidden
            className="absolute -right-1 -bottom-1 flex size-4 items-center justify-center rounded-full border border-primary bg-background text-foreground"
          >
            <UserIcon weight="bold" className="size-2.5" />
          </span>
        </TooltipTrigger>
        <TooltipContent side="bottom">
          <p>{name}</p>
        </TooltipContent>
      </Tooltip>
      <DropdownMenuContent className="w-fit min-w-56" side="bottom" align="end" sideOffset={8}>
        <DropdownMenuGroup>
          <DropdownMenuLabel className="p-0 font-normal">
            <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
              <Avatar>
                <AvatarFallback>{initials}</AvatarFallback>
              </Avatar>
              <div className="grid flex-1 text-left text-sm leading-tight">
                <span className="truncate font-medium">{name}</span>
                <span className="truncate text-xs">{user.email}</span>
              </div>
              {user.isSuperadmin && <RoleBadge role="superadmin" />}
            </div>
          </DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuGroup>
          <DropdownMenuItem render={<Link to="/profile" />}>
            <UserIcon />
            Mi perfil
          </DropdownMenuItem>
          {/* closeOnClick off: the menu stays open so the change is seen right away */}
          <DropdownMenuItem closeOnClick={false} onClick={toggleTheme}>
            {theme === "dark" ? <SunIcon /> : <MoonIcon />}
            {theme === "dark" ? "Modo claro" : "Modo oscuro"}
          </DropdownMenuItem>
          <DropdownMenuItem closeOnClick={false} onClick={toggleDensity}>
            <RowsIcon />
            {density === "compact" ? "Tablas cómodas" : "Tablas compactas"}
          </DropdownMenuItem>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem variant="destructive" onClick={() => void logout()}>
          <SignOutIcon />
          Cerrar sesión
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
