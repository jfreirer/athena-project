import { Link } from "@tanstack/react-router"
import { ChatCircleIcon, ClockCounterClockwiseIcon } from "@phosphor-icons/react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useHomeActivity } from "@/hooks/queries/home/use-home"
import { formatDateTime, formatRelative } from "@/lib/format"
import type { HomeActivityItem } from "@/services/home/home.types"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import { EventDescription } from "../comments/event-item"
import { TaskAssigneeAvatar } from "../tasks/task-badges"
import { CardEmpty, CardError, RowsSkeleton } from "./card-states"

const SHOWN = 8

/** What a feed item says about who did what, without the place it happened in. */
function Summary({ item }: { item: HomeActivityItem }) {
  if (item.type === "comment") {
    return (
      <>
        <ChatCircleIcon className="size-3.5 shrink-0" aria-hidden />
        <span>{item.task ? "comentó" : "comentó en el proyecto"}</span>
      </>
    )
  }
  return <EventDescription event={item.event} projectKey={item.project.key} />
}

function ActivityRow({ item }: { item: HomeActivityItem }) {
  const actor = item.type === "comment" ? item.comment.author : item.event.actor
  const place = item.task ? (
    <Link
      to="/projects/$projectId/tasks/$taskNumber"
      params={{ projectId: item.project.id, taskNumber: String(item.task.number) }}
      className="min-w-0 truncate font-medium text-foreground hover:underline"
    >
      <span className="font-mono">{item.task.identifier}</span> {item.task.title}
    </Link>
  ) : (
    <Link
      to="/projects/$projectId"
      params={{ projectId: item.project.id }}
      className="font-medium text-foreground hover:underline"
    >
      {item.project.name}
    </Link>
  )

  return (
    <li className="flex gap-3 py-2">
      <TaskAssigneeAvatar assignee={actor} className="mt-0.5 size-7" />
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <p className="flex flex-wrap items-center gap-x-1 gap-y-0.5 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">{userDisplayName(actor)}</span>
          <Summary item={item} />
          <time dateTime={item.createdAt} title={formatDateTime(item.createdAt)} className="ml-auto">
            {formatRelative(item.createdAt)}
          </time>
        </p>
        <p className="flex min-w-0 text-xs text-muted-foreground">{place}</p>
        {item.type === "comment" && (
          <p className="line-clamp-2 text-xs whitespace-pre-line text-muted-foreground">
            {item.comment.body}
          </p>
        )}
      </div>
    </li>
  )
}

/** The latest comments and changes in the projects the user can see. */
export function RecentActivityCard() {
  const activity = useHomeActivity({ page: 1, pageSize: SHOWN })

  return (
    <Card variant="flat" className="min-w-0">
      <CardHeader>
        <CardTitle className="text-base">Actividad reciente</CardTitle>
        <CardDescription>Comentarios y cambios en los proyectos que puedes ver.</CardDescription>
      </CardHeader>
      <CardContent>
        {activity.isPending ? (
          <RowsSkeleton rows={5} />
        ) : activity.isError ? (
          <CardError
            title="No se pudo cargar la actividad"
            error={activity.error}
            onRetry={() => void activity.refetch()}
          />
        ) : activity.data.items.length === 0 ? (
          <CardEmpty icon={ClockCounterClockwiseIcon} title="Sin actividad todavía">
            Los comentarios y los cambios en tareas aparecerán aquí.
          </CardEmpty>
        ) : (
          <ul className="divide-y">
            {activity.data.items.map((item) => (
              <ActivityRow key={`${item.type}-${item.id}`} item={item} />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}
