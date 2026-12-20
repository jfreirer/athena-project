import { useEffect, useRef, useState } from "react"
import { useLocation } from "@tanstack/react-router"
import { ChatCircleIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useAddComment, useTaskActivity } from "@/hooks/queries/comments/use-comments"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import type { ActivityFilter } from "@/services/comments/comments.types"
import type { Task } from "@/services/tasks/tasks.types"
import { CommentComposer } from "./comment-composer"
import { CommentItem } from "./comment-item"
import { EventItem } from "./event-item"

const FILTERS: { value: ActivityFilter; label: string }[] = [
  { value: "all", label: "Todo" },
  { value: "comments", label: "Comentarios" },
  { value: "history", label: "Historial" },
]

interface TaskActivityTabProps {
  projectId: string
  projectKey: string
  task: Task
  /** Can comment (project member or admin). */
  canComment: boolean
  /** Can delete anyone's comments (project admin). */
  canManageAll: boolean
}

/**
 * Activity of a work item: its comments and its history in one timeline, oldest at the
 * top ("Ver anteriores" loads older ones) and the comment box at the bottom.
 */
export function TaskActivityTab({
  projectId,
  projectKey,
  task,
  canComment,
  canManageAll,
}: TaskActivityTabProps) {
  const [only, setOnly] = useState<ActivityFilter>("all")
  const activity = useTaskActivity(projectId, task.number, only)
  const addComment = useAddComment(projectId, task.number)
  const { data: user } = useCurrentUser()

  // A link to a comment (from the assistant) scrolls to it; it may be on a page not loaded yet
  const hash = useLocation({ select: (location) => location.hash.replace(/^#/, "") })
  const anchorFound = useRef(false)
  useEffect(() => {
    if (!hash.startsWith("comentario-") || anchorFound.current) return
    const element = document.getElementById(hash)
    if (element) {
      anchorFound.current = true
      element.scrollIntoView({ block: "center" })
    } else if (activity.hasNextPage && !activity.isFetchingNextPage) {
      void activity.fetchNextPage()
    }
  }, [hash, activity.data, activity.hasNextPage, activity.isFetchingNextPage, activity])

  // Pages come newest first: the timeline reads oldest first
  const items = (activity.data?.pages.flatMap((page) => page.items) ?? []).toReversed()

  return (
    <div className="flex max-w-3xl flex-col gap-4">
      <div className="flex items-center gap-1" role="group" aria-label="Mostrar">
        {FILTERS.map((filter) => (
          <Button
            key={filter.value}
            variant={only === filter.value ? "secondary" : "ghost"}
            size="sm"
            aria-pressed={only === filter.value}
            onClick={() => setOnly(filter.value)}
          >
            {filter.label}
          </Button>
        ))}
      </div>

      {activity.isPending ? (
        <div className="flex flex-col gap-3">
          <Skeleton className="h-16 rounded-2xl" />
          <Skeleton className="h-6 w-2/3" />
        </div>
      ) : activity.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar la actividad</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(activity.error)}
            <Button variant="outline" size="sm" onClick={() => void activity.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : items.length === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ChatCircleIcon />
            </EmptyMedia>
            <EmptyTitle>{only === "history" ? "Sin cambios registrados" : "Sin comentarios"}</EmptyTitle>
            <EmptyDescription>
              {only === "history"
                ? "Aquí aparecerán los cambios de estado, responsable, fechas…"
                : canComment
                  ? "Escribe el primer comentario."
                  : "Todavía nadie ha comentado."}
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <ol className="relative flex flex-col gap-3 before:absolute before:top-2 before:bottom-2 before:left-3.5 before:w-px before:bg-border">
          {activity.hasNextPage && (
            <li className="relative pl-10">
              <Button
                variant="outline"
                size="sm"
                disabled={activity.isFetchingNextPage}
                onClick={() => void activity.fetchNextPage()}
              >
                {activity.isFetchingNextPage && <Spinner data-icon="inline-start" />}
                Ver anteriores
              </Button>
            </li>
          )}
          {items.map((item) => (
            <li key={item.id} className={cn("relative bg-background", item.type === "event" && "py-0.5")}>
              {item.type === "comment" ? (
                <CommentItem
                  projectId={projectId}
                  taskNumber={task.number}
                  comment={item.comment}
                  canEdit={canComment && item.comment.author.id === user.id}
                  canDelete={canComment && (canManageAll || item.comment.author.id === user.id)}
                />
              ) : (
                <EventItem event={item.event} projectKey={projectKey} />
              )}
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
