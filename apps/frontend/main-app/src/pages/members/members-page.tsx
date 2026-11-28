import { Link } from "@tanstack/react-router"
import { WarningCircleIcon, UsersIcon } from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { Can } from "@/components/can"
import { Forbidden } from "@/components/forbidden"
import { ListPagination } from "@/components/list-pagination"
import { ListSearchInput } from "@/components/list-search-input"
import { NoSearchResults } from "@/components/no-search-results"
import { RoleBadge } from "@/components/role-badge"
import { SortableTableHead } from "@/components/sortable-table-head"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useMembers } from "@/hooks/queries/members/use-members"
import { useCurrentOrganization } from "@/hooks/queries/organizations/use-current-organization"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useClampPage, useListSearch, useListSorting } from "@/hooks/use-list-search"
import { usePermissions } from "@/hooks/use-permissions"
import { TaskAssigneeAvatar } from "@/pages/tasks/task-badges"
import { formatDate } from "@/lib/format"
import { cn } from "@/lib/utils"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import type { MemberSortField } from "@/services/members/members.service"
import { AddMemberSheet } from "./add-member-sheet"
import { MemberActions } from "./member-actions"
import { MemberStatsCards } from "./member-stats-cards"

/** Members of the active organization. Everyone reads; admins and superadmins manage. */
export function MembersPage() {
  const { data: user } = useCurrentUser()
  const { data: organization } = useCurrentOrganization()
  const { can } = usePermissions()
  const activeOrganizationId = useActiveOrganizationId()
  const { page, pageSize, query, setPage, setPageSize } = useListSearch()
  const sorting = useListSorting<MemberSortField>("name")
  const members = useMembers({
    page,
    pageSize,
    search: query,
    sort: sorting.field,
    order: sorting.order,
  })
  useClampPage(page, members.data?.pages, members.isPlaceholderData, setPage)

  const canManage = can("members:manage")
  const organizationName = organization?.name ?? "la organización"

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader title="Usuarios" description={`Personas con acceso a ${organizationName}.`} />

      {activeOrganizationId && <MemberStatsCards />}

      {activeOrganizationId && (
        <div className="flex flex-wrap items-center justify-between gap-2">
          <ListSearchInput label="Buscar usuarios" placeholder="Buscar por nombre o correo…" />
          <Can permission="members:manage">
            <AddMemberSheet />
          </Can>
        </div>
      )}

      {!activeOrganizationId ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <UsersIcon />
            </EmptyMedia>
            <EmptyTitle>Ninguna organización seleccionada</EmptyTitle>
            <EmptyDescription>
              No perteneces a ninguna organización. Pide a un administrador que te añada.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : members.isPending ? (
        <MembersTableSkeleton />
      ) : members.isError ? (
        isForbidden(members.error) ? (
          <Forbidden description="No perteneces a esta organización. Elige otra en el selector de organizaciones." />
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudieron cargar los usuarios</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(members.error)}
              <Button variant="outline" size="sm" onClick={() => void members.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )
      ) : members.data.total === 0 && query ? (
        <NoSearchResults nothing="Ningún usuario" />
      ) : members.data.total === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <UsersIcon />
            </EmptyMedia>
            <EmptyTitle>Sin usuarios</EmptyTitle>
            <EmptyDescription>
              {canManage
                ? "Añade a la primera persona de la organización. Hazla administradora para que pueda gestionarla."
                : "Esta organización todavía no tiene usuarios."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div className="flex flex-col gap-3">
          <div
            className={cn(
              "transition-opacity",
              members.isPlaceholderData && "opacity-60",
            )}
            aria-busy={members.isPlaceholderData}
          >
            <Table>
              <TableHeader>
                <TableRow>
                  <SortableTableHead field="name" sorting={sorting}>
                    Usuario
                  </SortableTableHead>
                  <SortableTableHead field="role" sorting={sorting}>
                    Rol
                  </SortableTableHead>
                  <SortableTableHead
                    field="joined_at"
                    sorting={sorting}
                    firstOrder="desc"
                    className="hidden @2xl/main:table-cell"
                  >
                    Alta
                  </SortableTableHead>
                  {canManage && (
                    <TableHead className="w-12">
                      <span className="sr-only">Acciones</span>
                    </TableHead>
                  )}
                </TableRow>
              </TableHeader>
              <TableBody>
                {members.data.items.map((member) => {
                  const isSelf = member.id === user.id
                  return (
                    <TableRow key={member.id}>
                      <TableCell>
                        <div className="flex min-w-0 items-center gap-3">
                          <TaskAssigneeAvatar assignee={member} size="default" />
                          <div className="flex min-w-0 flex-col">
                            <span className="flex items-center gap-2 truncate font-medium">
                              <Link
                                to="/members/$userId"
                                params={{ userId: member.id }}
                                className="truncate hover:underline"
                              >
                                {member.fullName?.trim() || member.email}
                              </Link>
                              {isSelf && <span className="text-muted-foreground">(tú)</span>}
                              {member.disabled && <Badge variant="secondary">Desactivado</Badge>}
                            </span>
                            <span className="truncate text-xs text-muted-foreground">
                              {member.email}
                            </span>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="flex items-center gap-1.5">
                          <RoleBadge role={member.role} />
                          {member.isSuperadmin && <RoleBadge role="superadmin" />}
                        </span>
                      </TableCell>
                      <TableCell className="hidden text-muted-foreground @2xl/main:table-cell">
                        {formatDate(member.joinedAt)}
                      </TableCell>
                      {canManage && (
                        <TableCell className="text-right">
                          {/* A superadmin account is only managed by a superadmin */}
                          {(!member.isSuperadmin || can("superadmins:manage")) && (
                            <MemberActions
                              member={member}
                              isSelf={isSelf}
                              organizationName={organizationName}
                              showDetailLink
                            />
                          )}
                        </TableCell>
                      )}
                    </TableRow>
                  )
                })}
              </TableBody>
            </Table>
          </div>
          <ListPagination
            label="Paginación de usuarios"
            page={members.data.page}
            pages={members.data.pages}
            pageSize={members.data.pageSize}
            total={members.data.total}
            count={members.data.items.length}
            onPageSizeChange={(nextPageSize) => void setPageSize(nextPageSize)}
          />
        </div>
      )}
    </div>
  )
}

function MembersTableSkeleton() {
  return (
    <div className="flex flex-col gap-3">
      {Array.from({ length: 4 }, (_, index) => (
        <div key={index} className="flex items-center justify-between gap-4">
          <div className="flex flex-1 flex-col gap-1.5">
            <Skeleton className="h-4 w-40" />
            <Skeleton className="h-3 w-56" />
          </div>
          <Skeleton className="h-5 w-24" />
        </div>
      ))}
    </div>
  )
}
