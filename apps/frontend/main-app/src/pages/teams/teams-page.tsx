import { useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  WarningCircleIcon,
  DotsThreeIcon,
  PencilSimpleIcon,
  PlusIcon,
  TrashIcon,
  UsersIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { Can } from "@/components/can"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { Forbidden } from "@/components/forbidden"
import { ListPagination } from "@/components/list-pagination"
import { ListSearchInput } from "@/components/list-search-input"
import { NoSearchResults } from "@/components/no-search-results"
import { SortableTableHead } from "@/components/sortable-table-head"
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
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { toast } from "@/components/ui/toast"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useCurrentOrganization } from "@/hooks/queries/organizations/use-current-organization"
import { useDeleteTeam } from "@/hooks/queries/teams/use-team-mutations"
import { useTeams } from "@/hooks/queries/teams/use-teams"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useClampPage, useListSearch, useListSorting } from "@/hooks/use-list-search"
import { usePermissions } from "@/hooks/use-permissions"
import { formatDate, plural } from "@/lib/format"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import type { TeamSortField } from "@/services/teams/teams.service"
import type { TeamSummary } from "@/services/teams/teams.types"
import { TeamFormSheet } from "./team-form-sheet"
import { TeamStatsCards } from "./team-stats-cards"

type Selection = { team?: TeamSummary; open: boolean }

/** Teams of the active organization. Everyone reads; admins and superadmins manage. */
export function TeamsPage() {
  const { data: organization } = useCurrentOrganization()
  const activeOrganizationId = useActiveOrganizationId()
  const { page, pageSize, query, setPage, setPageSize } = useListSearch()
  const sorting = useListSorting<TeamSortField>("name")
  const teams = useTeams({
    page,
    pageSize,
    search: query,
    sort: sorting.field,
    order: sorting.order,
  })
  useClampPage(page, teams.data?.pages, teams.isPlaceholderData, setPage)
  const { can } = usePermissions()
  const canManage = can("teams:manage")
  const navigate = useNavigate()
  const deleteTeam = useDeleteTeam()

  const [creating, setCreating] = useState(false)
  // The selected team outlives `open` so panels and dialogs keep their content while closing
  const [editing, setEditing] = useState<Selection>({ open: false })
  const [deleting, setDeleting] = useState<Selection>({ open: false })

  const openTeam = (teamId: string) =>
    void navigate({ to: "/teams/$teamId", params: { teamId } })

  const onDelete = () => {
    const team = deleting.team
    if (!team) return
    deleteTeam.mutate(team.id, {
      onSuccess: () =>
        toast.add({ type: "success", title: "Equipo eliminado", description: team.name }),
      onSettled: () => setDeleting((current) => ({ ...current, open: false })),
    })
  }

  return (
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <PageHeader
        title="Equipos"
        description={`Grupos de trabajo de ${organization?.name ?? "la organización"}.`}
      />

      {activeOrganizationId && <TeamStatsCards />}

      {activeOrganizationId && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <ListSearchInput label="Buscar equipos" placeholder="Buscar por nombre o descripción…" />
          <Can permission="teams:manage">
            <Button onClick={() => setCreating(true)}>
              <PlusIcon data-icon="inline-start" />
              Nuevo equipo
            </Button>
          </Can>
        </div>
      )}

      {!activeOrganizationId ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <UsersThreeIcon />
            </EmptyMedia>
            <EmptyTitle>Ninguna organización seleccionada</EmptyTitle>
            <EmptyDescription>
              No perteneces a ninguna organización. Pide a un administrador que te añada.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : teams.isPending ? (
        <div className="flex flex-col gap-3 rounded-xl border p-4">
          {Array.from({ length: 4 }, (_, index) => (
            <div key={index} className="flex items-center justify-between gap-4">
              <div className="flex flex-1 flex-col gap-1.5">
                <Skeleton className="h-4 w-40" />
                <Skeleton className="h-3 w-64" />
              </div>
              <Skeleton className="h-4 w-8" />
            </div>
          ))}
        </div>
      ) : teams.isError ? (
        isForbidden(teams.error) ? (
          <Forbidden description="No perteneces a esta organización. Elige otra en el selector de organizaciones." />
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudieron cargar los equipos</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(teams.error)}
              <Button variant="outline" size="sm" onClick={() => void teams.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )
      ) : teams.data.total === 0 && query ? (
        <NoSearchResults nothing="Ningún equipo" />
      ) : teams.data.total === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <UsersThreeIcon />
            </EmptyMedia>
            <EmptyTitle>Sin equipos</EmptyTitle>
            <EmptyDescription>
              {canManage
                ? "Crea el primer grupo de trabajo de la organización."
                : "Esta organización todavía no tiene equipos."}
            </EmptyDescription>
          </EmptyHeader>
          {canManage && (
            <EmptyContent>
              <Button onClick={() => setCreating(true)}>
                <PlusIcon data-icon="inline-start" />
                Nuevo equipo
              </Button>
            </EmptyContent>
          )}
        </Empty>
      ) : (
        <div className="flex flex-col gap-3">
          <div
            className={cn(
              "transition-opacity",
              teams.isPlaceholderData && "opacity-60",
            )}
            aria-busy={teams.isPlaceholderData}
          >
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableTableHead field="name" sorting={sorting}>
                    Equipo
                  </SortableTableHead>
                  <SortableTableHead
                    field="member_count"
                    sorting={sorting}
                    firstOrder="desc"
                    align="right"
                    className="hidden @lg/main:table-cell"
                  >
                    Miembros
                  </SortableTableHead>
                  <SortableTableHead
                    field="created_at"
                    sorting={sorting}
                    firstOrder="desc"
                    className="hidden @3xl/main:table-cell"
                  >
                    Creado
                  </SortableTableHead>
                  {canManage && (
                    <TableHead className="w-12">
                      <span className="sr-only">Acciones</span>
                    </TableHead>
                  )}
                </TableRow>
              </TableHeader>
              <TableBody>
                {teams.data.items.map((team) => (
                  <TableRow key={team.id}>
                    <TableCell>
                      <div className="flex max-w-xl min-w-0 flex-col">
                        <Link
                          to="/teams/$teamId"
                          params={{ teamId: team.id }}
                          className="truncate font-medium hover:underline"
                        >
                          {team.name}
                        </Link>
                        <span className="truncate text-xs text-muted-foreground">
                          {team.description ?? "Sin descripción"}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell className="hidden text-right tabular-nums @lg/main:table-cell">
                      {team.memberCount}
                    </TableCell>
                    <TableCell className="hidden text-muted-foreground @3xl/main:table-cell">
                      {formatDate(team.createdAt)}
                    </TableCell>
                    {canManage && (
                      <TableCell className="text-right">
                        <DropdownMenu>
                          <DropdownMenuTrigger
                            render={
                              <Button
                                variant="ghost"
                                size="icon-sm"
                                aria-label={`Acciones para ${team.name}`}
                              />
                            }
                          >
                            <DotsThreeIcon />
                          </DropdownMenuTrigger>
                          <DropdownMenuContent align="end" className="w-fit">
                            <DropdownMenuGroup>
                              <DropdownMenuItem onClick={() => openTeam(team.id)}>
                                <UsersIcon />
                                Gestionar miembros
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => setEditing({ team, open: true })}>
                                <PencilSimpleIcon />
                                Editar
                              </DropdownMenuItem>
                            </DropdownMenuGroup>
                            <DropdownMenuSeparator />
                            <DropdownMenuGroup>
                              <DropdownMenuItem
                                variant="destructive"
                                onClick={() => setDeleting({ team, open: true })}
                              >
                                <TrashIcon />
                                Eliminar
                              </DropdownMenuItem>
                            </DropdownMenuGroup>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </TableCell>
                    )}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          <ListPagination
            label="Paginación de equipos"
            page={teams.data.page}
            pages={teams.data.pages}
            pageSize={teams.data.pageSize}
            total={teams.data.total}
            count={teams.data.items.length}
            onPageSizeChange={(nextPageSize) => void setPageSize(nextPageSize)}
          />
        </div>
      )}

      <TeamFormSheet
        open={creating}
        onOpenChange={setCreating}
        onSaved={(team) => openTeam(team.id)}
      />
      <TeamFormSheet
        open={editing.open}
        onOpenChange={(open) => setEditing((current) => ({ ...current, open }))}
        team={editing.team}
      />
      <ConfirmDialog
        open={deleting.open}
        onOpenChange={(open) => setDeleting((current) => ({ ...current, open }))}
        title={`¿Eliminar ${deleting.team?.name ?? "el equipo"}?`}
        description={
          deleting.team?.memberCount
            ? `Sus ${plural(deleting.team.memberCount, "miembro", "miembros")} saldrán del equipo, pero seguirán en la organización. Esta acción no se puede deshacer.`
            : "Esta acción no se puede deshacer."
        }
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteTeam.isPending}
      />
    </div>
  )
}
