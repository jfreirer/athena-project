import { Fragment } from "react"
import { Link } from "@tanstack/react-router"
import { FileTextIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { SimilarityBar } from "@/components/similarity-bar"
import { TabCount } from "@/components/tab-count"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { useTaskMentions } from "@/hooks/queries/mentions/use-mentions"
import { useRelatedItems } from "@/hooks/queries/related/use-related-items"
import { getErrorMessage } from "@/lib/http/error-message"
import { getRelatedErrorMessage } from "@/services/related/related.service"
import type { Mention } from "@/services/mentions/mentions.types"
import type { RelatedDocument, RelatedTask } from "@/services/related/related.types"
import type { Task } from "@/services/tasks/tasks.types"
import { TaskTypeIcon } from "./task-badges"

const ITEM = "flex min-w-0 flex-col gap-1.5"

/** Where a document comes from: its work item, its project, or the organization. */
function documentSource(item: RelatedDocument) {
  if (item.taskKey) return item.taskKey
  if (item.projectKey) return `${item.projectKey} · ${item.projectName}`
  return "Organización"
}

function RelatedTaskItem({ item }: { item: RelatedTask }) {
  return (
    <div className={ITEM}>
      <div className="flex min-w-0 items-center gap-2">
        <TaskTypeIcon type="task" className="size-3.5" />
        <Link
          to="/projects/$projectId/tasks/$taskNumber"
          params={{ projectId: item.projectId, taskNumber: String(item.number) }}
          target="_blank"
          className="min-w-0 truncate text-xs font-medium hover:underline"
        >
          <span className="font-mono text-muted-foreground">{item.key}</span> {item.title}
        </Link>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className="h-4 max-w-full truncate text-xs">
          {item.projectKey} · {item.projectName}
        </Badge>
        <SimilarityBar value={item.similarity} />
      </div>
    </div>
  )
}

function RelatedDocumentItem({ item }: { item: RelatedDocument }) {
  return (
    <div className={ITEM}>
      <div className="flex min-w-0 items-center gap-2">
        <FileTextIcon className="size-3.5 shrink-0 text-muted-foreground" aria-hidden />
        {item.projectId ? (
          <Link
            to="/projects/$projectId/documents"
            params={{ projectId: item.projectId }}
            className="min-w-0 truncate text-xs font-medium hover:underline"
          >
            {item.title}
          </Link>
        ) : (
          <Link to="/documents" className="min-w-0 truncate text-xs font-medium hover:underline">
            {item.title}
          </Link>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className="h-4 max-w-full truncate text-xs">
          {documentSource(item)}
        </Badge>
        <SimilarityBar value={item.similarity} />
      </div>
    </div>
  )
}

function MentionItem({ item }: { item: Mention }) {
  return (
    <div className={ITEM}>
      <div className="flex min-w-0 items-center gap-2">
        <TaskTypeIcon type="task" className="size-3.5" />
        <Link
          to="/projects/$projectId/tasks/$taskNumber"
          params={{ projectId: item.projectId, taskNumber: String(item.number) }}
          target="_blank"
          className="min-w-0 truncate text-xs font-medium hover:underline"
        >
          <span className="font-mono text-muted-foreground">{item.key}</span> {item.title}
        </Link>
      </div>
      <p className="line-clamp-2 text-xs text-muted-foreground">{item.excerpt}</p>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className="h-4 max-w-full truncate text-xs">
          {item.projectKey} · {item.projectName}
        </Badge>
      </div>
    </div>
  )
}

/** Tasks and comments that name this item by its key (read only). */
export function MentionsPanel({ projectId, task }: { projectId: string; task: Task }) {
  const mentions = useTaskMentions(projectId, task.id)

  if (mentions.isPending) {
    return <Skeleton className="h-10 w-full" />
  }
  if (mentions.isError) {
    return (
      <Alert variant="destructive">
        <WarningCircleIcon />
        <AlertTitle>No se pudieron buscar las menciones</AlertTitle>
        <AlertDescription>{getErrorMessage(mentions.error)}</AlertDescription>
      </Alert>
    )
  }
  if (mentions.data.length === 0) {
    return <p className="text-sm text-muted-foreground">Ninguna tarea ni comentario menciona esta tarea.</p>
  }
  return (
    <ul className="flex max-w-3xl flex-col gap-3">
      {mentions.data.map((item) => (
        <li key={item.taskId}>
          <MentionItem item={item} />
        </li>
      ))}
    </ul>
  )
}

/** Similar tasks and documents of a work item, from the index (read only). */
export function RelatedPanel({ projectId, task }: { projectId: string; task: Task }) {
  const related = useRelatedItems(projectId, task.id)

  if (related.isPending) {
    return (
      <div className="flex flex-col gap-3">
        {Array.from({ length: 4 }, (_, index) => (
          <Skeleton key={index} className="h-10 w-full" />
        ))}
      </div>
    )
  }
  if (related.isError) {
    return (
      <Alert variant="destructive">
        <WarningCircleIcon />
        <AlertTitle>No se pudo buscar lo parecido</AlertTitle>
        <AlertDescription>{getRelatedErrorMessage(related.error)}</AlertDescription>
      </Alert>
    )
  }

  const { indexed, tasks, documents } = related.data
  if (!indexed) {
    return (
      <p className="text-sm text-muted-foreground">
        Se buscará lo parecido cuando la tarea se haya indexado, un minuto después de guardarla.
      </p>
    )
  }
  if (tasks.length === 0 && documents.length === 0) {
    return <p className="text-sm text-muted-foreground">No hay tareas ni documentos parecidos.</p>
  }

  return (
    <div className="grid gap-x-6 gap-y-3 sm:grid-cols-2">
      <h2 className="flex items-center gap-2 text-xs font-medium">
        Tareas parecidas
        <TabCount value={tasks.length} />
      </h2>
      <h2 className="flex items-center gap-2 text-xs font-medium">
        Documentos
        <TabCount value={documents.length} />
      </h2>
      {Array.from({ length: Math.max(tasks.length, documents.length) }, (_, index) => (
        <Fragment key={index}>
          {tasks[index] ? <RelatedTaskItem item={tasks[index]} /> : <span />}
          {documents[index] ? <RelatedDocumentItem item={documents[index]} /> : <span />}
        </Fragment>
      ))}
    </div>
  )
}
