import { ChatCircleIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useAddComment, useProjectComments } from "@/hooks/queries/comments/use-comments"
import { getErrorMessage } from "@/lib/http/error-message"
import { CommentComposer } from "../comments/comment-composer"
import { CommentItem } from "../comments/comment-item"
import { useCurrentProject, useProjectPermissions } from "./project-context"

/** Comments on the current project itself (its items have their own, in their activity). */
export function ProjectCommentsPage() {
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const canComment = can("tasks:write")
  const canManageAll = can("project:manage")
  const { data: user } = useCurrentUser()
  const comments = useProjectComments(project.id)
  const addComment = useAddComment(project.id)

  // Pages come newest first: read oldest first
  const items = (comments.data?.pages.flatMap((page) => page.items) ?? []).toReversed()

  return (
    <div className="flex max-w-3xl flex-col gap-4">
      <p className="text-sm text-muted-foreground">
        Conversación general del proyecto. Para hablar de una tarea concreta, usa su pestaña
        «Actividad».
      </p>

      {comments.isPending ? (
        <div className="flex flex-col gap-3">
          <Skeleton className="h-16 rounded-2xl" />
          <Skeleton className="h-16 rounded-2xl" />
        </div>
      ) : comments.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudieron cargar los comentarios</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(comments.error)}
            <Button variant="outline" size="sm" onClick={() => void comments.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : items.length === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ChatCircleIcon />
            </EmptyMedia>
            <EmptyTitle>Sin comentarios</EmptyTitle>
            <EmptyDescription>
              {canComment ? "Escribe el primer comentario del proyecto." : "Todavía nadie ha comentado."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ol className="flex flex-col gap-3">
          {comments.hasNextPage && (
            <li>
              <Button
                variant="outline"
                size="sm"
                disabled={comments.isFetchingNextPage}
                onClick={() => void comments.fetchNextPage()}
              >
                {comments.isFetchingNextPage && <Spinner data-icon="inline-start" />}
                Ver anteriores
              </Button>
            </li>
          )}
          {items.map((comment) => (
            <li key={comment.id}>
              <CommentItem
                projectId={project.id}
                comment={comment}
                canEdit={canComment && comment.author.id === user.id}
                canDelete={canComment && (canManageAll || comment.author.id === user.id)}
              />
            </li>
          ))}
        </ol>
      )}

      {canComment && (
        <CommentComposer
          onSubmit={(body) => addComment.mutateAsync(body)}
          pending={addComment.isPending}
          error={addComment.error}
        />
      )}
    </div>
  )
}
