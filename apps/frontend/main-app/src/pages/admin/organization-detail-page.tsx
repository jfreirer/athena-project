import { useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  ArrowLeftIcon,
  DotsThreeIcon,
  InfoIcon,
  PencilSimpleIcon,
  TrashIcon,
  UsersIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { useQuery } from "@tanstack/react-query"

import { OrganizationFormSheet } from "@/components/organization-form-sheet"
import { PageHeader } from "@/components/page-header"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { currentOrganizationQueryOptions } from "@/hooks/queries/organizations/organizations.query"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { DeleteOrganizationDialog } from "@/pages/admin/organizations-page"
import { formatDate } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"

/** One organization of the platform. Superadmin only, guarded by the route. */
export function OrganizationDetailPage({ organizationId }: { organizationId: string }) {
  const navigate = useNavigate()
  const [editing, setEditing] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const switchOrganization = useSwitchOrganization()
  const organization = useQuery(currentOrganizationQueryOptions(organizationId))

  // Same as the list: the organization becomes the active one, then its users are shown
  const openMembers = () => {
    switchOrganization(organizationId)
    void navigate({ to: "/members" })
  }

  if (organization.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-7 w-48" />
        <Skeleton className="h-4 w-80" />
      </div>
    )
  }

  if (organization.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar la organización</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(organization.error)}
            <Button variant="outline" size="sm" onClick={() => void organization.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      </div>
    )
  }

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <div>
        <Button
          variant="ghost"
          size="sm"
          className="-ml-2"
          nativeButton={false}
          render={<Link to="/admin/organizations" />}
        >
          <ArrowLeftIcon data-icon="inline-start" />
          Organizaciones
        </Button>
      </div>

      <PageHeader
        title={organization.data.name}
        description={organization.data.description ?? "Sin descripción"}
        actions={
          <DropdownMenu>
            <DropdownMenuTrigger
              render={<Button variant="ghost" size="icon" aria-label="Acciones de la organización" />}
            >
              <DotsThreeIcon />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-fit">
              <DropdownMenuGroup>
                <DropdownMenuItem onClick={openMembers}>
                  <UsersIcon />
                  Gestionar usuarios
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => setEditing(true)}>
                  <PencilSimpleIcon />
                  Editar
                </DropdownMenuItem>
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
              <DropdownMenuGroup>
                <DropdownMenuItem variant="destructive" onClick={() => setDeleting(true)}>
                  <TrashIcon />
                  Eliminar
                </DropdownMenuItem>
              </DropdownMenuGroup>
            </DropdownMenuContent>
          </DropdownMenu>
        }
      >
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <span>Creada el {formatDate(organization.data.createdAt)}</span>
        </div>
      </PageHeader>

      <Alert className="border-primary/30 bg-primary/5">
        <InfoIcon className="text-primary" />
        <AlertDescription>
          Para gestionar los recursos de esta organización, actívala y ve a los menús correspondientes.
        </AlertDescription>
      </Alert>

      <OrganizationFormSheet open={editing} onOpenChange={setEditing} organization={organization.data} />
      <DeleteOrganizationDialog
        open={deleting}
        onOpenChange={setDeleting}
        organization={organization.data}
        onDeleted={() => void navigate({ to: "/admin/organizations" })}
      />
    </div>
  )
}
