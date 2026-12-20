import { useEffect } from "react"
import { CaretUpDownIcon, WarningCircleIcon } from "@phosphor-icons/react"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { useOrganizations } from "@/hooks/queries/organizations/use-organizations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { toOrganizationSwitcherItem } from "@/services/organizations/organizations.mappers"

/** Line of the sidebar footer, the same size as the user's row; folds to its logo when collapsed. */
const ROW_CLASS =
  "flex w-full items-center gap-2 rounded-lg p-1 text-left outline-none group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:p-0"

const LOGO_CLASS =
  "flex size-7 shrink-0 items-center justify-center rounded-full bg-background text-foreground [&_svg]:size-4"

/**
 * Organization selector of the sidebar footer: the active organization as a small line that opens
 * the list of the user's organizations. Loads them itself.
 */
export function OrganizationSwitcher() {
  const { data, isPending, isError } = useOrganizations()
  const activeOrganizationId = useActiveOrganizationId()
  const switchOrganization = useSwitchOrganization()

  const organizations = (data ?? []).map(toOrganizationSwitcherItem)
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

  if (isPending) {
    return (
      <div className={ROW_CLASS} aria-hidden>
        <Skeleton className="size-7 shrink-0 rounded-full" />
        <span className="grid flex-1 gap-1.5 group-data-[collapsible=icon]:hidden">
          <Skeleton className="h-3 w-24 rounded-full" />
          <Skeleton className="h-2.5 w-32 rounded-full" />
        </span>
      </div>
    )
  }

  if (isError) {
    return (
      <div
        className={`${ROW_CLASS} text-destructive`}
        title="No se pudieron cargar las organizaciones"
      >
        <span className={`${LOGO_CLASS} border border-destructive`} aria-hidden>
          <WarningCircleIcon />
        </span>
        <span className="truncate text-xs group-data-[collapsible=icon]:hidden">Error al cargar</span>
      </div>
    )
  }

  if (!activeOrganization) {
    return (
      <div className={ROW_CLASS}>
        <span className={LOGO_CLASS} aria-hidden />
        <span className="truncate text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">
          Sin organizaciones
        </span>
      </div>
    )
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Organización: ${activeOrganization.name}`}
        className={`${ROW_CLASS} group/org group-data-[collapsible=icon]:size-8! hover:bg-sidebar-accent focus-visible:ring-2 focus-visible:ring-sidebar-ring aria-expanded:bg-sidebar-accent`}
      >
        <span className={LOGO_CLASS} aria-hidden>
          {activeOrganization.logo}
        </span>
        <span className="grid min-w-0 flex-1 leading-tight group-data-[collapsible=icon]:hidden">
          <span className="truncate text-[13px] font-medium">{activeOrganization.name}</span>
          {activeOrganization.description && (
            <span className="truncate text-xs text-sidebar-foreground/60">
              {activeOrganization.description}
            </span>
          )}
        </span>
        <CaretUpDownIcon className="size-3.5 shrink-0 text-sidebar-foreground/50 opacity-0 transition-opacity group-hover/org:opacity-100 group-focus-visible/org:opacity-100 group-aria-expanded/org:opacity-100 group-data-[collapsible=icon]:hidden" />
      </DropdownMenuTrigger>
      <DropdownMenuContent className="w-fit min-w-56" side="right" align="end" sideOffset={8}>
        <DropdownMenuGroup>
          <DropdownMenuLabel className="text-xs text-muted-foreground">
            Organizaciones
          </DropdownMenuLabel>
          {organizations.map((organization) => (
            <DropdownMenuItem
              key={organization.id}
              onClick={() => switchOrganization(organization.id)}
              className="gap-2 p-2"
            >
              <div className="flex size-6 items-center justify-center rounded-full border">
                {organization.logo}
              </div>
              <div className="grid flex-1 leading-tight">
                <span className="truncate font-medium">{organization.name}</span>
                <span className="truncate text-xs text-muted-foreground">
                  {organization.description ?? organization.roleLabel}
                </span>
              </div>
              {organization.id === activeOrganization.id && (
                <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary dark:bg-primary/25 dark:text-foreground">
                  Activa
                </span>
              )}
            </DropdownMenuItem>
          ))}
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
