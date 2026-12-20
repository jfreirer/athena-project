import { useEffect, useMemo, useRef, useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  WarningCircleIcon,
  ArrowLeftIcon,
  DotsThreeIcon,
  PencilSimpleIcon,
  TrashIcon,
  UserMinusIcon,
  UsersThreeIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { TabCount } from "@/components/tab-count"
import { Can } from "@/components/can"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { Forbidden } from "@/components/forbidden"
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { toast } from "@/components/ui/toast"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useTeam } from "@/hooks/queries/teams/use-team"
import { useTeamMembers } from "@/hooks/queries/teams/use-team-members"
import { useDeleteTeam, useRemoveTeamMember } from "@/hooks/queries/teams/use-team-mutations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { usePermissions } from "@/hooks/use-permissions"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { TaskAssigneeAvatar } from "@/pages/tasks/task-badges"
import { formatDate, plural } from "@/lib/format"
import type { TeamMember } from "@/services/teams/teams.types"
import { AddTeamMembersSheet } from "./add-team-members-sheet"
import { TeamFormSheet } from "./team-form-sheet"

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404

const displayName = (member: TeamMember) => member.fullName?.trim() || member.email

/** A team of the active organization and its members. Everyone reads; admins manage. */
export function TeamDetailPage({ teamId }: { teamId: string }) {
  const navigate = useNavigate()
  const { data: user } = useCurrentUser()
  const { can } = usePermissions()
  const team = useTeam(teamId)
  const members = useTeamMembers(teamId)
  const deleteTeam = useDeleteTeam()
  const removeMember = useRemoveTeamMember()

  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  // The member outlives `open` so the dialog keeps its text while closing
  const [removing, setRemoving] = useState<{ member?: TeamMember; open: boolean }>({ open: false })

  const canManage = can("teams:manage")
  const memberIds = useMemo(() => new Set(members.data?.map((member) => member.id)), [members.data])

  // A team belongs to one organization: switching to another one goes back to the list
  const activeOrganizationId = useActiveOrganizationId()
  const openedIn = useRef(activeOrganizationId)
  useEffect(() => {
    if (activeOrganizationId !== openedIn.current) void navigate({ to: "/teams" })
  }, [activeOrganizationId, navigate])

  const onDelete = () => {
    if (!team.data) return
    const name = team.data.name
    deleteTeam.mutate(teamId, {
      onSuccess: () => {
        toast.add({ type: "success", title: "Equipo eliminado", description: name })
        void navigate({ to: "/teams" })
      },
      onSettled: () => setConfirmDelete(false),
    })
  }

  const onRemove = () => {
    const member = removing.member
    if (!member) return
    removeMember.mutate(
      { teamId, userId: member.id },
      {
        onSuccess: () =>
          toast.add({
            type: "success",
            title: "Miembro quitado",
            description: `${displayName(member)} ya no está en ${team.data?.name ?? "el equipo"}.`,
          }),
        onSettled: () => setRemoving((current) => ({ ...current, open: false })),
      },
    )
  }

  if (team.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-7 w-48" />
        <Skeleton className="h-4 w-80" />
        <Skeleton className="h-48 w-full rounded-xl" />
      </div>
    )
  }

  if (team.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        {isForbidden(team.error) ? (
          <Forbidden />
        ) : isNotFound(team.error) ? (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <UsersThreeIcon />
              </EmptyMedia>
              <EmptyTitle>Equipo no encontrado</EmptyTitle>
              <EmptyDescription>
                Puede que se haya eliminado o que pertenezca a otra organización.
              </EmptyDescription>
            </EmptyHeader>
            <EmptyContent>
              <Button variant="outline" nativeButton={false} render={<Link to="/teams" />}>
                Volver a equipos
              </Button>
            </EmptyContent>
          </Empty>
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo cargar el equipo</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(team.error)}
              <Button variant="outline" size="sm" onClick={() => void team.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )}
      </div>
    )
  }

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <div>
        <Button variant="ghost" size="sm" className="-ml-2" nativeButton={false} render={<Link to="/teams" />}>
          <ArrowLeftIcon data-icon="inline-start" />
          Equipos
        </Button>
      </div>

      <PageHeader
        title={<span className="truncate">{team.data.name}</span>}
        description={team.data.description ?? "Sin descripción"}
        actions={
          <Can permission="teams:manage">
            <DropdownMenu>
              <DropdownMenuTrigger
                render={<Button variant="ghost" size="icon" aria-label="Más acciones" />}
              >
                <DotsThreeIcon />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-fit">
                <DropdownMenuGroup>
                  <DropdownMenuItem onClick={() => setEditing(true)}>
                    <PencilSimpleIcon />
                    Editar
                  </DropdownMenuItem>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuGroup>
                  <DropdownMenuItem variant="destructive" onClick={() => setConfirmDelete(true)}>
                    <TrashIcon />
                    Eliminar
                  </DropdownMenuItem>
                </DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          </Can>
        }
      >
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          {members.data && (
            <>
              <span>{plural(members.data.length, "miembro", "miembros")}</span>
              <span aria-hidden>·</span>
            </>
          )}
          <span>Creado el {formatDate(team.data.createdAt)}</span>
        </div>
      </PageHeader>

      <Tabs defaultValue="members" className="flex-1 gap-4">
        <TabsList variant="line" className="w-full justify-start">
          <TabsTrigger value="members" className="flex-none">
            <UsersThreeIcon />
            Miembros
            <TabCount value={members.data?.length} />
          </TabsTrigger>
        </TabsList>
        <TabsContent value="members">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm text-muted-foreground">Personas que forman parte de este equipo.</p>
            <Can permission="teams:manage">
              <AddTeamMembersSheet teamId={teamId} teamName={team.data.name} memberIds={memberIds} />
            </Can>
          </div>
          {members.isPending ? (
            <div className="flex flex-col gap-3">
              {Array.from({ length: 3 }, (_, index) => (
                <div key={index} className="flex flex-col gap-1.5">
                  <Skeleton className="h-4 w-40" />
                  <Skeleton className="h-3 w-56" />
                </div>
              ))}
            </div>
          ) : members.isError ? (
            <Alert variant="destructive">
              <WarningCircleIcon />
              <AlertTitle>No se pudieron cargar los miembros</AlertTitle>
              <AlertDescription className="flex flex-col items-start gap-2">
                {getErrorMessage(members.error)}
                <Button variant="outline" size="sm" onClick={() => void members.refetch()}>
                  Reintentar
                </Button>
              </AlertDescription>
            </Alert>
          ) : members.data.length === 0 ? (
            <Empty>
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <UsersThreeIcon />
                </EmptyMedia>
                <EmptyTitle>Equipo sin miembros</EmptyTitle>
                <EmptyDescription>
                  {canManage
                    ? "Añade a las personas de la organización que forman parte de este equipo."
                    : "Todavía no hay nadie en este equipo."}
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            <div>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Miembro</TableHead>
                    {canManage && (
                      <TableHead className="w-12">
                        <span className="sr-only">Acciones</span>
                      </TableHead>
                    )}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {members.data.map((member) => (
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
                                {displayName(member)}
                              </Link>
                              {member.id === user.id && (
                                <span className="text-muted-foreground">(tú)</span>
                              )}
                            </span>
                            <span className="truncate text-xs text-muted-foreground">
                              {member.email}
                            </span>
                          </div>
                        </div>
                      </TableCell>
                      {canManage && (
                        <TableCell className="text-right">
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            aria-label={`Quitar a ${displayName(member)} del equipo`}
                            onClick={() => setRemoving({ member, open: true })}
                          >
                            <UserMinusIcon />
                          </Button>
                        </TableCell>
                      )}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          )}
        </TabsContent>
      </Tabs>

      <TeamFormSheet open={editing} onOpenChange={setEditing} team={team.data} />
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={`¿Eliminar ${team.data.name}?`}
        description={
          members.data?.length
            ? `Sus ${plural(members.data.length, "miembro", "miembros")} saldrán del equipo, pero seguirán en la organización. Esta acción no se puede deshacer.`
            : "Esta acción no se puede deshacer."
        }
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteTeam.isPending}
      />
      <ConfirmDialog
        open={removing.open}
        onOpenChange={(open) => setRemoving((current) => ({ ...current, open }))}
        title={`¿Quitar a ${removing.member ? displayName(removing.member) : ""} del equipo?`}
        description="Seguirá perteneciendo a la organización y a sus otros equipos."
        confirmLabel="Quitar"
        onConfirm={onRemove}
        pending={removeMember.isPending}
      />
    </div>
  )
}
