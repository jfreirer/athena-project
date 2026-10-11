import * as React from "react"
import { BookOpenIcon, LayoutDashboardIcon, Settings2Icon, UsersIcon } from "lucide-react"

import { NavMain, type NavItem } from "@/components/nav-main"
import { OrganizationSwitcher } from "@/components/organization-switcher"
import {
  Sidebar,
  SidebarContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSkeleton,
  SidebarRail,
} from "@/components/ui/sidebar"
import { useOrganizations } from "@/hooks/queries/organizations/use-organizations"
import { toOrganizationSwitcherItem } from "@/services/organizations/organizations.mappers"

/** Main navigation: one entry per page of the app. */
const navItems: NavItem[] = [
  {
    title: "Inicio",
    to: "/",
    icon: <LayoutDashboardIcon />,
  },
  // Pending pages: shown disabled until they get a `to`.
  {
    title: "Documentación",
    icon: <BookOpenIcon />,
  },
  {
    title: "Personal",
    icon: <UsersIcon />,
    items: [{ title: "Equipos" }, { title: "Usuarios" }],
  },
  {
    title: "Configuración",
    icon: <Settings2Icon />,
  },
]

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const { data: organizationsData, isPending, isError } = useOrganizations()

  const organizations = (organizationsData ?? []).map(toOrganizationSwitcherItem)

  return (
    <Sidebar collapsible="icon" {...props}>
      <SidebarHeader>
        {isPending ? (
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuSkeleton showIcon />
            </SidebarMenuItem>
          </SidebarMenu>
        ) : isError ? (
          <SidebarMenu>
            <SidebarMenuItem>
              <SidebarMenuButton disabled className="text-muted-foreground">
                No se pudieron cargar las organizaciones
              </SidebarMenuButton>
            </SidebarMenuItem>
          </SidebarMenu>
        ) : (
          <OrganizationSwitcher organizations={organizations} />
        )}
      </SidebarHeader>
      <SidebarContent>
        <NavMain label="Plataforma" items={navItems} />
      </SidebarContent>
      <SidebarRail />
    </Sidebar>
  )
}
