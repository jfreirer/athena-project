import * as React from "react"
import { BankIcon } from "@phosphor-icons/react"

import { NavMain } from "@/components/nav-main"
import {
  adminNavItems,
  filterNavItems,
  organizationNavItems,
  workspaceNavItems,
} from "@/components/nav-items"
import {
  Sidebar,
  SidebarContent,
  SidebarHeader,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { usePermissions } from "@/hooks/use-permissions"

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
        <span className="flex min-w-0 items-center gap-2 px-2 group-data-[collapsible=icon]:hidden">
          <BankIcon weight="fill" className="size-6 shrink-0" />
          <span className="truncate text-base font-semibold tracking-tight">Athena</span>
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
