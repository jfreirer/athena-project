import * as React from "react"

import { NavMain } from "@/components/nav-main"
import {
  adminNavItems,
  filterNavItems,
  organizationSections,
  workspaceNavItems,
} from "@/components/nav-items"
import { OrganizationSwitcher } from "@/components/organization-switcher"
import { CommandPaletteTrigger } from "@/components/command-palette"
import { UserMenu } from "@/components/user-menu"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
} from "@/components/ui/sidebar"
import { usePermissions } from "@/hooks/use-permissions"

export function AppSidebar({
  onOpenPalette,
  ...props
}: React.ComponentProps<typeof Sidebar> & { onOpenPalette: () => void }) {
  const { can, isSuperadmin } = usePermissions()

  const visibleWorkspaceNavItems = filterNavItems(workspaceNavItems, can)
  const visibleOrganizationSections = organizationSections
    .map((section) => ({ label: section.label, items: filterNavItems(section.items, can) }))
    .filter((section) => section.items.length > 0)
  const visibleAdminNavItems = isSuperadmin ? filterNavItems(adminNavItems, can) : []

  return (
    <Sidebar variant="inset" collapsible="icon" {...props}>
      <SidebarHeader>
        {/* Aligned with the footer rows below: both start 8px inside the header, where the logo and avatar start */}
        <div className="flex items-start gap-1.5 px-2 pb-1.5 group-data-[collapsible=icon]:hidden">
          <span className="text-[34px] leading-none font-semibold tracking-[-0.035em]">
            Athena<span className="text-sidebar-primary">.</span>
          </span>
          <span aria-hidden className="mt-[6px] h-5 w-[2px] shrink-0 rounded-full bg-sidebar-primary" />
          <span className="pt-[7px] text-[13px] leading-none font-medium tracking-[0.18em] text-sidebar-foreground/55 uppercase">
            Manager
          </span>
        </div>
        <CommandPaletteTrigger onOpen={onOpenPalette} />
      </SidebarHeader>
      <SidebarContent className="gap-2 pt-3">
        {visibleWorkspaceNavItems.length > 0 && (
          <NavMain label="Mi espacio de trabajo" items={visibleWorkspaceNavItems} />
        )}
        {visibleOrganizationSections.map((section) => (
          <NavMain key={section.label} label={section.label} items={section.items} />
        ))}
        {visibleAdminNavItems.length > 0 && (
          <NavMain label="Plataforma" items={visibleAdminNavItems} />
        )}
      </SidebarContent>
      <SidebarFooter className="border-t border-sidebar-border">
        {/* Same rhythm as the sections of the menu: a label of the same height; its rows are taller
            (two lines), so they get more room between them */}
        <div className="flex flex-col gap-px rounded-xl px-1 group-data-[collapsible=icon]:p-0">
          <p className="flex h-8 items-center px-1 text-[10px] leading-none font-medium tracking-[0.1em] text-sidebar-foreground/55 uppercase group-data-[collapsible=icon]:hidden">
            Tu perfil
          </p>
          <div className="flex flex-col gap-2 group-data-[collapsible=icon]:gap-1">
            <OrganizationSwitcher />
            <UserMenu />
          </div>
        </div>
      </SidebarFooter>
    </Sidebar>
  )
}
