import { useEffect, useMemo, useRef, useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  ArrowLeftIcon,
  DotsThreeIcon,
  KanbanIcon,
  PencilSimpleIcon,
  TrashIcon,
  UsersThreeIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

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
import { toast } from "@/components/ui/toast"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useProject } from "@/hooks/queries/projects/use-project"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import {
  useDeleteProject,
  useRemoveProjectMember,
} from "@/hooks/queries/projects/use-project-mutations"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { usePermissions } from "@/hooks/use-permissions"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { formatDate, plural } from "@/lib/format"
import type { ProjectMember } from "@/services/projects/projects.types"
import { AddProjectMembersDialog } from "./add-project-members-dialog"
import { ProjectKeyBadge, ProjectRoleBadge } from "./project-badges"
import { ProjectFormDialog } from "./project-form-dialog"
import { ProjectMemberActions } from "./project-member-actions"

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404

const displayName = (member: ProjectMember) => member.fullName?.trim() || member.email

/**
 * A project of the active organization and its members. Visible to its members and to
 * organization admins; managed by project admins and organization admins.
 */
export function ProjectDetailPage({ projectId }: { projectId: string }) {
  const navigate = useNavigate()
  const { data: user } = useCurrentUser()
  const { can, canInProject } = usePermissions()
  const project = useProject(projectId)
  // Wait for the project: if it answers 404 there are no members to ask for
  const members = useProjectMembers(projectId, { enabled: project.isSuccess })
  const deleteProject = useDeleteProject()
  const removeMember = useRemoveProjectMember()

  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  // The member outlives `open` so the dialog keeps its text while closing
  const [removing, setRemoving] = useState<{ member?: ProjectMember; open: boolean }>({
    open: false,
  })

  const isOrganizationAdmin = can("projects:manage")
  const canManage = !!project.data && canInProject(project.data.role, "project:manage")
  const memberRoles = useMemo(
    () => new Map(members.data?.map((member) => [member.id, member.role])),
    [members.data],
  )

  // A project belongs to one organization: switching to another one goes back to the list
  const activeOrganizationId = useActiveOrganizationId()
  const openedIn = useRef(activeOrganizationId)
  useEffect(() => {
    if (activeOrganizationId !== openedIn.current) void navigate({ to: "/projects" })
  }, [activeOrganizationId, navigate])

  const onDelete = () => {
    if (!project.data) return
    const name = project.data.name
    deleteProject.mutate(projectId, {
      onSuccess: () => {
        toast.add({ type: "success", title: "Proyecto eliminado", description: name })
        void navigate({ to: "/projects" })
      },
      onSettled: () => setConfirmDelete(false),
    })
  }

  const removingSelf = removing.member?.id === user.id
  // Leaving a project you only see as a member: you can no longer open it
  const leavesProject = removingSelf && !isOrganizationAdmin

  const onRemove = () => {
    const member = removing.member
    if (!member) return
    const projectName = project.data?.name ?? "el proyecto"
    removeMember.mutate(
      { projectId, userId: member.id, losesAccess: leavesProject },
      {
        onSuccess: () => {
          toast.add({
            type: "success",
            title: removingSelf ? "Has salido del proyecto" : "Miembro quitado",
            description: removingSelf
              ? projectName
              : `${displayName(member)} ya no participa en ${projectName}.`,
          })
          if (leavesProject) void navigate({ to: "/projects" })
        },
        onSettled: () => setRemoving((current) => ({ ...current, open: false })),
      },
    )
  }

  if (project.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-7 w-48" />
        <Skeleton className="h-4 w-80" />
        <Skeleton className="h-48 w-full rounded-xl" />
      </div>
    )
  }

  if (project.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        {isForbidden(project.error) ? (
          <Forbidden />
        ) : isNotFound(project.error) ? (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <KanbanIcon />
              </EmptyMedia>
              <EmptyTitle>Proyecto no encontrado</EmptyTitle>
              <EmptyDescription>
                Puede que se haya eliminado, que pertenezca a otra organización o que no
                participes en él.
              </EmptyDescription>
            </EmptyHeader>
            <EmptyContent>
              <Button variant="outline" render={<Link to="/projects" />}>
                Volver a proyectos
              </Button>
            </EmptyContent>
          </Empty>
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo cargar el proyecto</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(project.error)}
              <Button variant="outline" size="sm" onClick={() => void project.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
      <div>
        <Button variant="ghost" size="sm" className="-ml-2" render={<Link to="/projects" />}>
          <ArrowLeftIcon data-icon="inline-start" />
          Proyectos
        </Button>
      </div>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex min-w-0 flex-col gap-1">
          <div className="flex min-w-0 items-center gap-2">
            <ProjectKeyBadge projectKey={project.data.key} />
            <h1 className="truncate text-xl font-semibold">{project.data.name}</h1>
          </div>
          <p className="text-sm text-muted-foreground">
            {project.data.description ?? "Sin descripción"}
          </p>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <span>Tu rol:</span>
            <ProjectRoleBadge role={project.data.role} />
            <span aria-hidden>·</span>
            {members.data && (
              <>
                <span>{plural(members.data.length, "miembro", "miembros")}</span>
                <span aria-hidden>·</span>
              </>
            )}
            <span>Creado el {formatDate(project.data.createdAt)}</span>
          </div>
        </div>
        {canManage && (
          <div className="flex items-center gap-2">
            <AddProjectMembersDialog
              projectId={projectId}
              projectName={project.data.name}
              memberRoles={memberRoles}
            />
            <DropdownMenu>
              <DropdownMenuTrigger
                render={<Button variant="outline" size="icon" aria-label="Más acciones" />}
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
                {isOrganizationAdmin && (
                  <>
                    <DropdownMenuSeparator />
                    <DropdownMenuGroup>
                      <DropdownMenuItem
                        variant="destructive"
                        onClick={() => setConfirmDelete(true)}
                      >
                        <TrashIcon />
                        Eliminar proyecto
                      </DropdownMenuItem>
                    </DropdownMenuGroup>
                  </>
                )}
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        )}
      </div>

      <h2 className="text-sm font-medium">Miembros</h2>

      {members.isPending ? (
        <div className="flex flex-col gap-3 rounded-xl border p-4">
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
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <UsersThreeIcon />
            </EmptyMedia>
            <EmptyTitle>Proyecto sin miembros</EmptyTitle>
            <EmptyDescription>
              {canManage
                ? "Añade a las personas de la organización que trabajarán en este proyecto."
                : "Todavía no hay nadie en este proyecto."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div className="rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Miembro</TableHead>
                <TableHead>Rol</TableHead>
                <TableHead className="hidden md:table-cell">Añadido</TableHead>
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
                  </TableCell>
                  <TableCell>
                    <ProjectRoleBadge role={member.role} />
                  </TableCell>
                  <TableCell className="hidden text-muted-foreground md:table-cell">
                    {formatDate(member.addedAt)}
                  </TableCell>
                  {canManage && (
                    <TableCell className="text-right">
                      <ProjectMemberActions
                        projectId={projectId}
                        member={member}
                        isSelf={member.id === user.id}
                        onRemove={() => setRemoving({ member, open: true })}
                      />
                    </TableCell>
                  )}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <ProjectFormDialog open={editing} onOpenChange={setEditing} project={project.data} />
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={`¿Eliminar ${project.data.name}?`}
        description={
          members.data?.length
            ? `Sus ${plural(members.data.length, "miembro", "miembros")} perderán el acceso al proyecto, pero seguirán en la organización. Esta acción no se puede deshacer.`
            : "Esta acción no se puede deshacer."
        }
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteProject.isPending}
      />
      <ConfirmDialog
        open={removing.open}
        onOpenChange={(open) => setRemoving((current) => ({ ...current, open }))}
        title={
          removingSelf
            ? "¿Salir del proyecto?"
            : `¿Quitar a ${removing.member ? displayName(removing.member) : ""} del proyecto?`
        }
        description={
          leavesProject
            ? "Dejarás de ver el proyecto. Solo un administrador del proyecto podrá volver a añadirte."
            : removingSelf
              ? "Seguirás pudiendo gestionarlo como administrador de la organización."
              : "Seguirá perteneciendo a la organización y a sus otros proyectos."
        }
        confirmLabel={removingSelf ? "Salir" : "Quitar"}
        onConfirm={onRemove}
        pending={removeMember.isPending}
      />
    </div>
  )
}
