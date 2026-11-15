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
import {
  Sidebar,
  SidebarContent,
  SidebarHeader,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { usePermissions } from "@/hooks/use-permissions"
import type { Permission } from "@/lib/permissions"

/** "Mi espacio de trabajo" section: home and projects, where tasks are managed. */
const workspaceNavItems: NavItem[] = [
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
]

/** "Organización" section: knowledge and people of the organization. */
const organizationNavItems: NavItem[] = [
  {
    title: "Conocimiento e IA",
    icon: <BookOpenIcon />,
    permission: "organization:read",
    defaultOpen: true,
    items: [
      { title: "Documentación", to: "/documents", permission: "organization:read" },
      { title: "Busqueda", to: "/search", permission: "organization:read" },
      { title: "Indexación", to: "/indexing", permission: "indexing:manage" },
    ],
  },
  {
    title: "Personas",
    icon: <UsersIcon />,
    defaultOpen: true,
    items: [
      { title: "Usuarios", to: "/members", permission: "members:read" },
      { title: "Equipos", to: "/teams", permission: "teams:read" },
    ],
  },
]

/** Platform section: superadmin only. */
const adminNavItems: NavItem[] = [
  {
    title: "Organizaciones",
    to: "/admin/organizations",
    icon: <BuildingsIcon />,
    permission: "organizations:list-all",
  },
  {
    title: "Configuración",
    to: "/admin/settings",
    icon: <GearSixIcon />,
    permission: "settings:manage",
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

const isMac = () => /Mac|iPhone|iPad/.test(navigator.platform)

/** Button that folds the navigation sidebar to its icons and unfolds it again. */
function NavigationToggle() {
  const { open } = useSidebar()
  const label = open ? "Contraer barra lateral" : "Expandir barra lateral"
  const shortcut = isMac() ? "⌘B" : "Ctrl+B"

  return (
    <Tooltip>
      <TooltipTrigger render={<SidebarTrigger size="icon-lg" />} />
      <TooltipContent side="bottom">
        <p>
          {label} <kbd className="ml-1 rounded border px-1 font-mono text-[0.7rem]">{shortcut}</kbd>
        </p>
      </TooltipContent>
    </Tooltip>
  )
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const { can, isSuperadmin } = usePermissions()

  const visibleWorkspaceNavItems = filterNavItems(workspaceNavItems, can)
  const visibleOrganizationNavItems = filterNavItems(organizationNavItems, can)
  const visibleAdminNavItems = isSuperadmin ? filterNavItems(adminNavItems, can) : []

  return (
    <Sidebar variant="inset" collapsible="icon" {...props}>
      <SidebarHeader className="flex-row items-center justify-between gap-2 group-data-[collapsible=icon]:justify-center">
        <span className="truncate px-2 text-base font-semibold group-data-[collapsible=icon]:hidden">
          Athena
        </span>
        <NavigationToggle />
      </SidebarHeader>
      <SidebarContent className="gap-4">
        {visibleWorkspaceNavItems.length > 0 && (
          <NavMain label="Mi espacio de trabajo" items={visibleWorkspaceNavItems} />
        )}
        {visibleOrganizationNavItems.length > 0 && (
          <NavMain label="Organización" items={visibleOrganizationNavItems} />
        )}
        {/* Secondary nav: `mt-auto` pushes it to the bottom of the sidebar content. */}
        {visibleAdminNavItems.length > 0 && (
          <NavMain className="mt-auto mb-4" label="Plataforma" items={visibleAdminNavItems} />
        )}
      </SidebarContent>
    </Sidebar>
  )
}
