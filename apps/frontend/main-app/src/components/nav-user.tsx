import { RoleBadge } from "@/components/role-badge"
import {
  Avatar,
  AvatarFallback,
} from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar"
import { useLogout } from "@/hooks/queries/auth/use-logout"
import { getUserDisplayName, getUserInitials } from "@/services/auth/auth.mappers"
import type { User } from "@/services/auth/auth.types"
import { Link } from "@tanstack/react-router"
import { CaretUpDownIcon, SignOutIcon, UserIcon } from "@phosphor-icons/react"

interface NavUserProps {
  user: User
  variant?: "sidebar" | "header"
}

export function NavUser({ user, variant = "sidebar" }: NavUserProps) {
  const { isMobile } = useSidebar()
  const logout = useLogout()
  const name = getUserDisplayName(user)
  const initials = getUserInitials(user)

  const avatar = (
    <Avatar>
      <AvatarFallback>{initials}</AvatarFallback>
    </Avatar>
  )

  const menuItems = (
    <>
      <DropdownMenuGroup>
        <DropdownMenuLabel className="p-0 font-normal">
          <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
            {avatar}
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
      </DropdownMenuGroup>
      <DropdownMenuSeparator />
      <DropdownMenuItem variant="destructive" onClick={() => void logout()}>
        <SignOutIcon />
        Cerrar sesión
      </DropdownMenuItem>
    </>
  )

  if (variant === "header") {
    return (
      <DropdownMenu>
        <DropdownMenuTrigger
          render={
            <Button
              variant="ghost"
              size="icon"
              className="relative rounded-full aria-expanded:bg-muted"
              aria-label={`Menú de usuario: ${name}`}
            />
          }
        >
          {avatar}
        </DropdownMenuTrigger>
        <DropdownMenuContent
          className="w-fit"
          side="bottom"
          align="end"
          sideOffset={4}
        >
          {menuItems}
        </DropdownMenuContent>
      </DropdownMenu>
    )
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger
            render={
              <SidebarMenuButton size="lg" className="aria-expanded:bg-muted" />
            }
          >
            {avatar}
            <div className="grid flex-1 text-left text-sm leading-tight">
              <span className="truncate font-medium">{name}</span>
              <span className="truncate text-xs">{user.email}</span>
            </div>
            <CaretUpDownIcon className="ml-auto size-4" />
          </DropdownMenuTrigger>
          <DropdownMenuContent
            className="w-fit"
            side={isMobile ? "bottom" : "right"}
            align="end"
            sideOffset={4}
          >
            {menuItems}
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
