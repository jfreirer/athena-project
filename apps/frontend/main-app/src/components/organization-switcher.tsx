import { useEffect, useState } from "react"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from "@/components/ui/sidebar"
import { OrganizationFormDialog } from "@/components/organization-form-dialog"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { usePermissions } from "@/hooks/use-permissions"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import type { OrganizationSwitcherItem } from "@/services/organizations/organizations.mappers"
import { CaretUpDownIcon, PlusIcon } from "@phosphor-icons/react"

export function OrganizationSwitcher({
  organizations,
}: {
  organizations: OrganizationSwitcherItem[]
}) {
  const { isMobile } = useSidebar()
  const activeOrganizationId = useActiveOrganizationId()
  const switchOrganization = useSwitchOrganization()
  const { can } = usePermissions()
  const [creating, setCreating] = useState(false)

  // Fall back to the first organization when nothing (or a foreign/stale id) is stored.
  const activeOrganization =
    organizations.find((organization) => organization.id === activeOrganizationId) ??
    organizations[0]

  const resolvedOrganizationId = activeOrganization?.id
  useEffect(() => {
    if (resolvedOrganizationId && resolvedOrganizationId !== activeOrganizationId) {
      switchOrganization(resolvedOrganizationId)
    }
  }, [resolvedOrganizationId, activeOrganizationId, switchOrganization])

  if (!activeOrganization) {
    return null
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger
            render={
              <SidebarMenuButton
                size="lg"
                className="data-open:bg-sidebar-accent data-open:text-sidebar-accent-foreground"
              />
            }
          >
            <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
              {activeOrganization.logo}
            </div>
            <div className="grid flex-1 text-left text-sm leading-tight">
              <span className="truncate font-medium">{activeOrganization.name}</span>
              <span className="truncate text-xs">{activeOrganization.description}</span>
            </div>
            <CaretUpDownIcon className="ml-auto" />
          </DropdownMenuTrigger>
          <DropdownMenuContent
            className="w-fit"
            align="start"
            side={isMobile ? "bottom" : "right"}
            sideOffset={4}
          >
            <DropdownMenuGroup>
              <DropdownMenuLabel className="text-xs text-muted-foreground">
                Organizaciones
              </DropdownMenuLabel>
              {organizations.map((organization, index) => (
                <DropdownMenuItem
                  key={organization.id}
                  onClick={() => switchOrganization(organization.id)}
                  className="gap-2 p-2"
                >
                  <div className="flex size-6 items-center justify-center rounded-md border">
                    {organization.logo}
                  </div>
                  {organization.name}
                  <DropdownMenuShortcut>⌘{index + 1}</DropdownMenuShortcut>
                </DropdownMenuItem>
              ))}
            </DropdownMenuGroup>
            {can("organizations:create") && (
              <>
                <DropdownMenuSeparator />
                <DropdownMenuGroup>
                  <DropdownMenuItem className="gap-2 p-2" onClick={() => setCreating(true)}>
                    <div className="flex size-6 items-center justify-center rounded-md border bg-transparent">
                      <PlusIcon className="size-4" />
                    </div>
                    <div className="font-medium text-muted-foreground">
                      Añadir organización
                    </div>
                  </DropdownMenuItem>
                </DropdownMenuGroup>
              </>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
        <OrganizationFormDialog
          open={creating}
          onOpenChange={setCreating}
          onSaved={(organization) => switchOrganization(organization.id)}
        />
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
