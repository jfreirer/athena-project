import { useState } from "react"
import { DotsThreeIcon, PencilSimpleIcon, TrashIcon } from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { toast } from "@/components/ui/toast"
import { useDeleteComment, useUpdateComment } from "@/hooks/queries/comments/use-comments"
import { commentElementId } from "@/lib/comment-anchor"
import { formatDateTime, formatRelative } from "@/lib/format"
import type { Comment } from "@/services/comments/comments.types"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import { TaskAssigneeAvatar } from "../tasks/task-badges"
import { CommentComposer } from "./comment-composer"
import { PlainText } from "./plain-text"

interface CommentItemProps {
  projectId: string
  /** Work item of the comment (undefined: a project comment). */
  taskNumber?: number
  comment: Comment
  canEdit: boolean
  canDelete: boolean
}

/** A comment: author, when, its text, and (author/admin) edit and delete. */
export function CommentItem({ projectId, taskNumber, comment, canEdit, canDelete }: CommentItemProps) {
  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const updateComment = useUpdateComment(projectId, taskNumber)
  const deleteComment = useDeleteComment(projectId, taskNumber)

  return (
    <article
      id={commentElementId(comment.id)}
      className="flex gap-3"
      aria-label={`Comentario de ${userDisplayName(comment.author)}`}
    >
      <TaskAssigneeAvatar assignee={comment.author} className="mt-0.5 size-7" />
      <div className="flex min-w-0 flex-1 flex-col gap-1 rounded-2xl border bg-card px-3 py-2">
        <div className="flex items-center gap-2 text-xs">
          <span className="font-medium">{userDisplayName(comment.author)}</span>
          <time dateTime={comment.createdAt} title={formatDateTime(comment.createdAt)} className="text-muted-foreground">
            {formatRelative(comment.createdAt)}
          </time>
          {comment.editedAt && (
            <span className="text-muted-foreground" title={`Editado el ${formatDateTime(comment.editedAt)}`}>
              · editado
            </span>
          )}
          {(canEdit || canDelete) && !editing && (
            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <Button variant="ghost" size="icon-xs" className="ml-auto" aria-label="Acciones del comentario" />
                }
              >
                <DotsThreeIcon />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-fit">
                <DropdownMenuGroup>
                  {canEdit && (
                    <DropdownMenuItem onClick={() => setEditing(true)}>
                      <PencilSimpleIcon />
                      Editar
                    </DropdownMenuItem>
                  )}
                  {canDelete && (
                    <DropdownMenuItem variant="destructive" onClick={() => setConfirmDelete(true)}>
                      <TrashIcon />
                      Eliminar
                    </DropdownMenuItem>
                  )}
                </DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
        {editing ? (
          <CommentComposer
            initialValue={comment.body}
            submitLabel="Guardar"
            autoFocus
            pending={updateComment.isPending}
            onCancel={() => setEditing(false)}
            onSubmit={(body) =>
              updateComment.mutateAsync({ commentId: comment.id, body }).then(() => setEditing(false))
            }
          />
        ) : (
          <PlainText text={comment.body} className="text-sm" />
        )}
      </div>
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title="¿Eliminar este comentario?"
        description="Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        pending={deleteComment.isPending}
        onConfirm={() =>
          deleteComment.mutate(comment.id, {
            onSuccess: () => toast.add({ type: "success", title: "Comentario eliminado" }),
            onSettled: () => setConfirmDelete(false),
          })
        }
      />
    </article>
  )
}
