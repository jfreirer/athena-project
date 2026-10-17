import { useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import {
  WarningCircleIcon,
  BuildingsIcon,
  DotsThreeIcon,
  PencilSimpleIcon,
  PlusIcon,
  TrashIcon,
  UsersIcon,
} from "@phosphor-icons/react"

import { ListPagination } from "@/components/list-pagination"
import { ListSearchInput } from "@/components/list-search-input"
import { NoSearchResults } from "@/components/no-search-results"
import { SortableTableHead } from "@/components/sortable-table-head"
import { OrganizationFormSheet } from "@/components/organization-form-sheet"
import { RoleBadge } from "@/components/role-badge"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { toast } from "@/components/ui/toast"
import { useDeleteOrganization } from "@/hooks/queries/organizations/use-delete-organization"
import { useAllOrganizations } from "@/hooks/queries/organizations/use-all-organizations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useClampPage, useListSearch, useListSorting } from "@/hooks/use-list-search"
import { useSwitchOrganization } from "@/hooks/use-switch-organization"
import { formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import { getErrorMessage } from "@/lib/http/error-message"
import type { OrganizationSortField } from "@/services/organizations/organizations.service"
import type { Organization } from "@/services/organizations/organizations.types"

/** Every organization of the platform (superadmin only, guarded by the route). */
export function OrganizationsPage() {
  const { page, pageSize, query, setPage, setPageSize } = useListSearch()
  const sorting = useListSorting<OrganizationSortField>("name")
  const organizations = useAllOrganizations({
    page,
    pageSize,
    search: query,
    sort: sorting.field,
    order: sorting.order,
  })
  useClampPage(page, organizations.data?.pages, organizations.isPlaceholderData, setPage)
  const activeOrganizationId = useActiveOrganizationId()
  const switchOrganization = useSwitchOrganization()
  const navigate = useNavigate()

  const [creating, setCreating] = useState(false)
  // The selected organization outlives `open` so panels and dialogs keep their content while closing
  const [editing, setEditing] = useState<{ organization?: Organization; open: boolean }>({
    open: false,
  })
  const [deleting, setDeleting] = useState<{ organization?: Organization; open: boolean }>({
    open: false,
  })

  const openMembers = (organization: Organization) => {
    switchOrganization(organization.id)
    void navigate({ to: "/members" })
  }

  return (
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex flex-col gap-1">
          <h1 className="text-xl font-semibold">Organizaciones</h1>
          <p className="text-sm text-muted-foreground">
            Todas las organizaciones de la plataforma. Como superadmin tienes control total sobre
            todas ellas.
          </p>
        </div>
        <Button onClick={() => setCreating(true)}>
          <PlusIcon data-icon="inline-start" />
          Nueva organización
        </Button>
      </div>

      <ListSearchInput label="Buscar organizaciones" placeholder="Buscar por nombre o dominio…" />

      {organizations.isPending ? (
        <div className="flex flex-col gap-3 rounded-xl border p-4">
          {Array.from({ length: 4 }, (_, index) => (
            <Skeleton key={index} className="h-6 w-full" />
          ))}
        </div>
      ) : organizations.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudieron cargar las organizaciones</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(organizations.error)}
            <Button variant="outline" size="sm" onClick={() => void organizations.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : organizations.data.total === 0 && query ? (
        <NoSearchResults nothing="Ninguna organización" />
      ) : organizations.data.total === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <BuildingsIcon />
            </EmptyMedia>
            <EmptyTitle>Sin organizaciones</EmptyTitle>
            <EmptyDescription>Crea la primera organización de la plataforma.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div className="flex flex-col gap-3">
          <div
            className={cn(
              "rounded-xl border transition-opacity",
              organizations.isPlaceholderData && "opacity-60",
            )}
            aria-busy={organizations.isPlaceholderData}
          >
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableTableHead field="name" sorting={sorting}>
                    Organización
                  </SortableTableHead>
                  <SortableTableHead
                    field="member_count"
                    sorting={sorting}
                    firstOrder="desc"
                    align="right"
                  >
                    Usuarios
                  </SortableTableHead>
                  <TableHead>Tu rol</TableHead>
                  <SortableTableHead
                    field="created_at"
                    sorting={sorting}
                    firstOrder="desc"
                    className="hidden md:table-cell"
                  >
                    Creada
                  </SortableTableHead>
                  <TableHead className="w-12">
                    <span className="sr-only">Acciones</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {organizations.data.items.map((organization) => (
                  <TableRow key={organization.id}>
                    <TableCell>
                      <div className="flex min-w-0 flex-col">
                        <span className="flex items-center gap-2 truncate font-medium">
                          {organization.name}
                          {organization.id === activeOrganizationId && (
                            <Badge variant="outline">Activa</Badge>
                          )}
                        </span>
                        <span className="truncate text-xs text-muted-foreground">
                          {organization.domain ?? "Sin dominio"}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {organization.memberCount}
                    </TableCell>
                    <TableCell>
                      {organization.role ? (
                        <RoleBadge role={organization.role} />
                      ) : (
                        <span className="text-muted-foreground">No eres miembro</span>
                      )}
                    </TableCell>
                    <TableCell className="hidden text-muted-foreground md:table-cell">
                      {formatDate(organization.createdAt)}
                    </TableCell>
                    <TableCell className="text-right">
                      <DropdownMenu>
                        <DropdownMenuTrigger
                          render={
                            <Button
                              variant="ghost"
                              size="icon-sm"
                              aria-label={`Acciones para ${organization.name}`}
                            />
                          }
                        >
                          <DotsThreeIcon />
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end" className="w-fit">
                          <DropdownMenuGroup>
                            <DropdownMenuItem onClick={() => openMembers(organization)}>
                              <UsersIcon />
                              Gestionar usuarios
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => setEditing({ organization, open: true })}>
                              <PencilSimpleIcon />
                              Editar
                            </DropdownMenuItem>
                          </DropdownMenuGroup>
                          <DropdownMenuSeparator />
                          <DropdownMenuGroup>
                            <DropdownMenuItem
                              variant="destructive"
                              onClick={() => setDeleting({ organization, open: true })}
                            >
                              <TrashIcon />
                              Eliminar
                            </DropdownMenuItem>
                          </DropdownMenuGroup>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <ListPagination
            label="Paginación de organizaciones"
            page={organizations.data.page}
            pages={organizations.data.pages}
            pageSize={organizations.data.pageSize}
            total={organizations.data.total}
            count={organizations.data.items.length}
            onPageSizeChange={(nextPageSize) => void setPageSize(nextPageSize)}
          />
        </div>
      )}

      <OrganizationFormSheet open={creating} onOpenChange={setCreating} />
      <OrganizationFormSheet
        open={editing.open}
        onOpenChange={(open) => setEditing((current) => ({ ...current, open }))}
        organization={editing.organization}
      />
      <DeleteOrganizationDialog
        open={deleting.open}
        onOpenChange={(open) => setDeleting((current) => ({ ...current, open }))}
        organization={deleting.organization}
      />
    </div>
  )
}

function DeleteOrganizationDialog({
  open,
  onOpenChange,
  organization,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  organization: Organization | undefined
}) {
  const deleteOrganization = useDeleteOrganization()

  const onDelete = () => {
    if (!organization) return
    deleteOrganization.mutate(organization.id, {
      onSuccess: () => {
        toast.add({ type: "success", title: "Organización eliminada", description: organization.name })
        onOpenChange(false)
      },
      // The global toast explains why (e.g. it still has members)
      onError: () => onOpenChange(false),
    })
  }

  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>¿Eliminar {organization?.name}?</AlertDialogTitle>
          <AlertDialogDescription>
            Solo se pueden eliminar organizaciones vacías: quita antes a sus usuarios y elimina
            sus equipos. Esta acción no se puede deshacer.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleteOrganization.isPending}>Cancelar</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            onClick={onDelete}
            disabled={deleteOrganization.isPending}
          >
            {deleteOrganization.isPending && <Spinner data-icon="inline-start" />}
            Eliminar
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
