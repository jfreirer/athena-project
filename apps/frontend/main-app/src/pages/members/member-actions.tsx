import { useState } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  DotsThreeIcon,
  PencilSimpleIcon,
  ShieldIcon,
  ShieldSlashIcon,
  UserIcon,
  UserMinusIcon,
} from "@phosphor-icons/react"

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
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import { useChangeMemberRole } from "@/hooks/queries/members/use-change-member-role"
import { useRemoveMember } from "@/hooks/queries/members/use-remove-member"
import type { Member } from "@/services/members/members.types"
import { ORGANIZATION_ROLE_NOUNS } from "@/services/organizations/organizations.mappers"
import { MemberEditSheet } from "./member-edit-sheet"

interface MemberActionsProps {
  member: Member
  /** The row is the current user. */
  isSelf: boolean
  organizationName: string
  /** Called after removing someone else from the organization. */
  onRemoved?: () => void
  /** Include a "Ver detalle" entry (in lists; not on the detail page itself). */
  showDetailLink?: boolean
  /** Button of a page header, the size of the other pages' actions (instead of a row action). */
  headerAction?: boolean
}

/** Role change and removal of one member. Only rendered for admins/superadmins. */
export function MemberActions({
  member,
  isSelf,
  organizationName,
  onRemoved,
  showDetailLink = false,
  headerAction = false,
}: MemberActionsProps) {
  const navigate = useNavigate()
  const changeRole = useChangeMemberRole()
  const removeMember = useRemoveMember()
  const [confirmRemoval, setConfirmRemoval] = useState(false)
  const [editing, setEditing] = useState(false)

  const name = member.fullName?.trim() || member.email
  const nextRole = member.role === "admin" ? "member" : "admin"

  const onChangeRole = () =>
    changeRole.mutate(
      { userId: member.id, role: nextRole },
      {
        onSuccess: () =>
          toast.add({
            type: "success",
            title: "Rol actualizado",
            description: `${name} ahora es ${ORGANIZATION_ROLE_NOUNS[nextRole]}.`,
          }),
      },
    )

  const onRemove = () =>
    removeMember.mutate(member.id, {
      onSuccess: () => {
        setConfirmRemoval(false)
        toast.add({
          type: "success",
          title: isSelf ? "Has salido de la organización" : "Usuario quitado",
          description: isSelf ? undefined : `${name} ya no tiene acceso a ${organizationName}.`,
        })
        // Without membership the current user can no longer see this page
        if (isSelf) void navigate({ to: "/" })
        else onRemoved?.()
      },
      onError: () => setConfirmRemoval(false),
    })

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger
          render={
            <Button
              variant={headerAction ? "outline" : "ghost"}
              size={headerAction ? "icon" : "icon-sm"}
              aria-label={`Acciones para ${name}`}
              disabled={changeRole.isPending}
            />
          }
        >
          {changeRole.isPending ? <Spinner /> : <DotsThreeIcon />}
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-fit">
          {showDetailLink && (
            <>
              <DropdownMenuGroup>
                <DropdownMenuItem
                  render={<Link to="/members/$userId" params={{ userId: member.id }} />}
                >
                  <UserIcon />
                  Ver detalle
                </DropdownMenuItem>
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
            </>
          )}
          <DropdownMenuGroup>
            <DropdownMenuItem onClick={() => setEditing(true)}>
              <PencilSimpleIcon />
              Editar
            </DropdownMenuItem>
            <DropdownMenuItem onClick={onChangeRole}>
              {nextRole === "admin" ? <ShieldIcon /> : <ShieldSlashIcon />}
              {nextRole === "admin" ? "Hacer administrador" : "Hacer Project Manager"}
            </DropdownMenuItem>
          </DropdownMenuGroup>
          <DropdownMenuSeparator />
          <DropdownMenuGroup>
            <DropdownMenuItem variant="destructive" onClick={() => setConfirmRemoval(true)}>
              <UserMinusIcon />
              {isSelf ? "Salir de la organización" : "Quitar de la organización"}
            </DropdownMenuItem>
          </DropdownMenuGroup>
        </DropdownMenuContent>
      </DropdownMenu>

      <MemberEditSheet
        open={editing}
        onOpenChange={setEditing}
        member={member}
        organizationName={organizationName}
      />

      <AlertDialog open={confirmRemoval} onOpenChange={setConfirmRemoval}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {isSelf ? "¿Salir de la organización?" : `¿Quitar a ${name}?`}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {isSelf
                ? `Perderás el acceso a ${organizationName} y a sus equipos. Solo un administrador podrá volver a añadirte.`
                : `Perderá el acceso a ${organizationName} y saldrá de todos sus equipos. Su cuenta no se elimina.`}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={removeMember.isPending}>Cancelar</AlertDialogCancel>
            <AlertDialogAction
              variant="destructive"
              onClick={onRemove}
              disabled={removeMember.isPending}
            >
              {removeMember.isPending && <Spinner data-icon="inline-start" />}
              {isSelf ? "Salir" : "Quitar"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}
