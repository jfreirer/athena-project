import { useEffect } from "react"
import { CaretUpDownIcon, WarningCircleIcon } from "@phosphor-icons/react"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuShortcut,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { Skeleton } from "@/components/ui/skeleton"
import { useOrganizations } from "@/hooks/queries/organizations/use-organizations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { toOrganizationSwitcherItem } from "@/services/organizations/organizations.mappers"

/** Same look as the user's avatar next to it: a 40 px circle with a primary border. */
const BUTTON_CLASS =
  "flex size-10 shrink-0 items-center justify-center rounded-full border-[1.5px] border-primary bg-muted text-muted-foreground [&_svg]:size-5"

/**
 * Organization selector of the header: a circle with the active organization that opens the
 * list of the user's organizations. Loads them itself.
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

  if (isPending) return <Skeleton className="size-10 shrink-0 rounded-full" aria-hidden />

  if (isError) {
    return (
      <span
        className={`${BUTTON_CLASS} border-destructive text-destructive`}
        title="No se pudieron cargar las organizaciones"
        role="img"
        aria-label="No se pudieron cargar las organizaciones"
      >
        <WarningCircleIcon />
      </span>
    )
  }

  if (!activeOrganization) return null

  return (
    <DropdownMenu>
      <Tooltip>
        <TooltipTrigger
          render={
            <DropdownMenuTrigger
              aria-label={`Organización: ${activeOrganization.name}`}
              className={`${BUTTON_CLASS} relative outline-none focus-visible:ring-2 focus-visible:ring-ring/50 aria-expanded:ring-2 aria-expanded:ring-ring/30`}
            />
          }
        >
          {activeOrganization.logo}
          {/* Hints that it is a selector: there is a list behind it */}
          <span
            aria-hidden
            className="absolute -right-1 -bottom-1 flex size-4 items-center justify-center rounded-full border border-primary bg-background text-foreground"
          >
            <CaretUpDownIcon weight="bold" className="size-2.5!" />
          </span>
        </TooltipTrigger>
        <TooltipContent side="bottom">
          <p>{activeOrganization.name}</p>
        </TooltipContent>
      </Tooltip>
      <DropdownMenuContent className="w-fit min-w-56" align="end" side="bottom" sideOffset={8}>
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
              <div className="flex size-6 items-center justify-center rounded-full border">
                {organization.logo}
              </div>
              <div className="grid flex-1 leading-tight">
                <span className="truncate font-medium">{organization.name}</span>
                <span className="truncate text-xs text-muted-foreground">
                  {organization.description}
                </span>
              </div>
              {organization.id === activeOrganization.id ? (
                <span className="rounded-full bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary dark:bg-primary/25 dark:text-foreground">
                  Activa
                </span>
              ) : (
                <DropdownMenuShortcut>⌘{index + 1}</DropdownMenuShortcut>
              )}
            </DropdownMenuItem>
          ))}
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
