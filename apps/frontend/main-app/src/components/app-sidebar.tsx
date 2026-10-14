import * as React from "react"
import {
  BookOpenIcon,
  BuildingsIcon,
  GearSixIcon,
  KanbanIcon,
  SquaresFourIcon,
  UsersIcon,
} from "@phosphor-icons/react"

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
import { usePermissions } from "@/hooks/use-permissions"
import type { Permission } from "@/lib/permissions"
import { toOrganizationSwitcherItem } from "@/services/organizations/organizations.mappers"

/** Main navigation: one entry per page of the app. */
const navItems: NavItem[] = [
  {
    title: "Inicio",
    to: "/",
    icon: <SquaresFourIcon />,
  },
  {
    title: "Proyectos",
    to: "/projects",
    icon: <KanbanIcon />,
    permission: "projects:read",
  },
  // Pending pages: shown disabled until they get a `to`.
  {
    title: "Documentación",
    icon: <BookOpenIcon />,
  },
  {
    title: "Personas",
    icon: <UsersIcon />,
    items: [
      { title: "Usuarios", to: "/members", permission: "members:read" },
      { title: "Equipos", to: "/teams", permission: "teams:read" },
    ],
  },
  {
    title: "Configuración",
    icon: <GearSixIcon />,
    permission: "organization:update",
  },
]

/** Platform administration: superadmin only. */
const adminNavItems: NavItem[] = [
  {
    title: "Organizaciones",
    to: "/admin/organizations",
    icon: <BuildingsIcon />,
    permission: "organizations:list-all",
  },
]

/** Drops the entries the user is not allowed to see (and groups left empty). */
function filterNavItems(items: NavItem[], can: (permission: Permission) => boolean) {
  const allowed = (item: { permission?: Permission }) => !item.permission || can(item.permission)

  return items.filter(allowed).flatMap((item) => {
    if (!item.items) return [item]
    const subItems = item.items.filter(allowed)
    return subItems.length ? [{ ...item, items: subItems }] : []
  })
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const { data: organizationsData, isPending, isError } = useOrganizations()
  const { can } = usePermissions()

  const organizations = (organizationsData ?? []).map(toOrganizationSwitcherItem)
  const visibleNavItems = filterNavItems(navItems, can)
  const visibleAdminNavItems = filterNavItems(adminNavItems, can)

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
        <NavMain label="Organización" items={visibleNavItems} />
        {visibleAdminNavItems.length > 0 && (
          <NavMain label="Plataforma" items={visibleAdminNavItems} />
        )}
      </SidebarContent>
      <SidebarRail />
    </Sidebar>
  )
}
