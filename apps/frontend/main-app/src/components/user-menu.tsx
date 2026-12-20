import { Link } from "@tanstack/react-router"
import { CaretUpDownIcon, MoonIcon, SignOutIcon, SunIcon, UserIcon } from "@phosphor-icons/react"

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
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useLogout } from "@/hooks/queries/auth/use-logout"
import { useTheme } from "@/hooks/use-theme"
import { getUserDisplayName, getUserInitials } from "@/services/auth/auth.mappers"

/** Row with the current user at the foot of the sidebar: opens a menu with their profile and "log out". */
export function UserMenu() {
  const { data: user } = useCurrentUser()
  const logout = useLogout()
  const { theme, toggleTheme } = useTheme()
  const name = getUserDisplayName(user)
  const initials = getUserInitials(user)

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Menú de ${name}`}
        className="group/user flex w-full items-center gap-2 rounded-lg p-1 text-left outline-none hover:bg-sidebar-accent focus-visible:ring-2 focus-visible:ring-sidebar-ring aria-expanded:bg-sidebar-accent group-data-[collapsible=icon]:size-8! group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:p-0"
      >
        <Avatar className="size-7">
          <AvatarFallback>{initials}</AvatarFallback>
        </Avatar>
        <span className="grid min-w-0 flex-1 leading-tight group-data-[collapsible=icon]:hidden">
          <span className="truncate text-[13px] font-medium">{name}</span>
          <span className="truncate text-xs text-sidebar-foreground/60">{user?.email}</span>
        </span>
        <CaretUpDownIcon className="size-3.5 shrink-0 text-sidebar-foreground/50 opacity-0 transition-opacity group-hover/user:opacity-100 group-focus-visible/user:opacity-100 group-aria-expanded/user:opacity-100 group-data-[collapsible=icon]:hidden" />
      </DropdownMenuTrigger>
      <DropdownMenuContent className="w-fit min-w-56" side="right" align="end" sideOffset={8}>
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
