import { DotsThreeIcon, UserMinusIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import { useChangeProjectMemberRole } from "@/hooks/queries/projects/use-project-mutations"
import { PROJECT_ROLE_LABELS, PROJECT_ROLES } from "@/services/projects/projects.mappers"
import type { ProjectMember, ProjectRole } from "@/services/projects/projects.types"

interface ProjectMemberActionsProps {
  projectId: string
  member: ProjectMember
  /** The row is the current user. */
  isSelf: boolean
  /** Asks for confirmation before removing the member (the page owns the dialog). */
  onRemove: () => void
}

/** Role change and removal of one project member. Only rendered for project managers. */
export function ProjectMemberActions({
  projectId,
  member,
  isSelf,
  onRemove,
}: ProjectMemberActionsProps) {
  const changeRole = useChangeProjectMemberRole()
  const name = member.fullName?.trim() || member.email

  const onChangeRole = (role: ProjectRole) => {
    if (role === member.role) return
    changeRole.mutate(
      { projectId, userId: member.id, role },
      {
        onSuccess: () =>
          toast.add({
            type: "success",
            title: "Rol actualizado",
            description: `${isSelf ? "Ahora eres" : `${name} ahora es`} ${PROJECT_ROLE_LABELS[role].toLowerCase()} del proyecto.`,
          }),
      },
    )
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        render={
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`Acciones para ${name}`}
            disabled={changeRole.isPending}
          />
        }
      >
        {changeRole.isPending ? <Spinner /> : <DotsThreeIcon />}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-fit min-w-44">
        <DropdownMenuGroup>
          <DropdownMenuLabel>Rol en el proyecto</DropdownMenuLabel>
          <DropdownMenuRadioGroup
            value={member.role}
            onValueChange={(value) => onChangeRole(value as ProjectRole)}
          >
            {PROJECT_ROLES.map((role) => (
              <DropdownMenuRadioItem key={role} value={role}>
                {PROJECT_ROLE_LABELS[role]}
              </DropdownMenuRadioItem>
            ))}
          </DropdownMenuRadioGroup>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuGroup>
          <DropdownMenuItem variant="destructive" onClick={onRemove}>
            <UserMinusIcon />
            {isSelf ? "Salir del proyecto" : "Quitar del proyecto"}
          </DropdownMenuItem>
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
