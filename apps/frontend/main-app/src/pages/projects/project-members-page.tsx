import { useMemo, useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import { UsersThreeIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Badge } from "@/components/ui/badge"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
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
import { toast } from "@/components/ui/toast"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import { useRemoveProjectMember } from "@/hooks/queries/projects/use-project-mutations"
import { TaskAssigneeAvatar } from "@/pages/tasks/task-badges"
import { plural } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import type { ProjectMember } from "@/services/projects/projects.types"
import { AddProjectMembersSheet } from "./add-project-members-sheet"
import { ProjectRoleBadge } from "./project-badges"
import { useCurrentProject, useProjectPermissions } from "./project-context"
import { ProjectMemberActions } from "./project-member-actions"

const displayName = (member: ProjectMember) => member.fullName?.trim() || member.email

/** Members of the current project and their roles. Managed by project admins. */
export function ProjectMembersPage() {
  const project = useCurrentProject()
  const { can, isOrganizationAdmin } = useProjectPermissions()
  const navigate = useNavigate()
  const { data: user } = useCurrentUser()
  const members = useProjectMembers(project.id)
  const removeMember = useRemoveProjectMember()
  // The member outlives `open` so the dialog keeps its text while closing
  const [removing, setRemoving] = useState<{ member?: ProjectMember; open: boolean }>({
    open: false,
  })

  const canManage = can("project:manage")
  const memberRoles = useMemo(
    () => new Map(members.data?.map((member) => [member.id, member.role])),
    [members.data],
  )

  const removingSelf = removing.member?.id === user.id
  // Leaving a project you only see as a member: you can no longer open it
  const leavesProject = removingSelf && !isOrganizationAdmin

  const onRemove = () => {
    const member = removing.member
    if (!member) return
    removeMember.mutate(
      { projectId: project.id, userId: member.id, losesAccess: leavesProject },
      {
        onSuccess: () => {
          toast.add({
            type: "success",
            title: removingSelf ? "Has salido del proyecto" : "Miembro quitado",
            description: removingSelf
              ? project.name
              : `${displayName(member)} ya no participa en ${project.name}. Sus tareas quedan sin asignar.`,
          })
          if (leavesProject) void navigate({ to: "/projects" })
        },
        onSettled: () => setRemoving((current) => ({ ...current, open: false })),
      },
    )
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground">
          {members.data
            ? plural(members.data.length, "persona participa", "personas participan") +
              " en el proyecto."
            : "Personas que participan en el proyecto."}
        </p>
        {canManage && (
          <AddProjectMembersSheet
            projectId={project.id}
            projectName={project.name}
            memberRoles={memberRoles}
          />
        )}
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
            <EmptyTitle>Proyecto sin miembros</EmptyTitle>
            <EmptyDescription>
              {canManage
                ? "Añade a las personas de la organización que trabajarán en este proyecto."
                : "Todavía no hay nadie en este proyecto."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Miembro</TableHead>
                <TableHead>Rol</TableHead>
                <TableHead>Equipos</TableHead>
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
                  <TableCell>
                    <ProjectRoleBadge role={member.role} />
                  </TableCell>
                  <TableCell>
                    <div className="flex flex-wrap gap-1">
                      {member.teams.map((team) => (
                        <Badge
                          key={team.id}
                          variant="secondary"
                          className="h-4 px-1.5 text-[0.625rem]"
                          title={team.description ?? undefined}
                        >
                          {team.name}
                        </Badge>
                      ))}
                    </div>
                  </TableCell>
                  {canManage && (
                    <TableCell className="text-right">
                      <ProjectMemberActions
                        projectId={project.id}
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
            ? "Dejarás de ver el proyecto y tus tareas quedarán sin asignar. Solo un propietario del proyecto podrá volver a añadirte."
            : removingSelf
              ? "Tus tareas quedarán sin asignar. Seguirás pudiendo gestionarlo como administrador de la organización."
              : "Sus tareas del proyecto quedarán sin asignar. Seguirá perteneciendo a la organización y a sus otros proyectos."
        }
        confirmLabel={removingSelf ? "Salir" : "Quitar"}
        onConfirm={onRemove}
        pending={removeMember.isPending}
      />
    </div>
  )
}
