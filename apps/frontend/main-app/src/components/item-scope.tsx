import { Link } from "@tanstack/react-router"
import { BuildingsIcon, KanbanIcon, ListChecksIcon } from "@phosphor-icons/react"

import { Badge } from "@/components/ui/badge"

/** Where the badges of a scope lead to (without it, they are plain labels). */
export interface ItemScopeLinks {
  /** The organization badge. */
  onOrganization?: () => void
  /** The project badge, e.g. to select it in a tree. */
  onProject?: () => void
  /** The task badge opens the task, in its tab of documents. */
  task?: { projectId: string; number: number }
}

/** The number of a task code ("ATH-12" → 12). */
export const taskNumberOf = (identifier: string) => Number(identifier.split("-").pop())

const CLICKABLE = "cursor-pointer"

/**
 * Where an item lives, by code, each one with the icon of what it is: the key of its project
 * (ATH, filled, with the project icon) and, when it belongs to a task, the code of the task
 * (ATH-12, outlined, with the task icon). Something of the organization says "Organización",
 * filled and with the icon of the organization (the one of the header). The name of the
 * project is in the tooltip. Items with the same title (several manuals, "Gracias" comments)
 * are told apart by this. With `links`, the badges lead to what they name.
 */
export function ItemScope({
  projectKey,
  taskIdentifier,
  projectName,
  isDocument = false,
  links,
}: {
  projectKey: string | null
  taskIdentifier: string | null
  /** Tooltip of the project badge. */
  projectName?: string | null
  /** A document of a task says so in the tooltip of the task. */
  isDocument?: boolean
  links?: ItemScopeLinks
}) {
  if (!projectKey) {
    return (
      <Badge
        variant="secondary"
        className={`shrink-0 ${links?.onOrganization ? CLICKABLE : ""}`}
        title="Documento de la organización"
        render={links?.onOrganization ? <button type="button" onClick={links.onOrganization} /> : undefined}
      >
        <BuildingsIcon aria-hidden />
        Organización
      </Badge>
    )
  }
  const task = links?.task && taskIdentifier ? links.task : undefined
  return (
    <span className="flex items-center gap-1.5">
      <Badge
        variant="secondary"
        className={`shrink-0 font-mono tracking-wide ${links?.onProject ? CLICKABLE : ""}`}
        title={
          (projectName ? `Proyecto: ${projectName}` : "Proyecto") +
          (links?.onProject ? " · Ver en el árbol" : "")
        }
        render={links?.onProject ? <button type="button" onClick={links.onProject} /> : undefined}
      >
        <KanbanIcon aria-hidden />
        {projectKey}
      </Badge>
      {taskIdentifier && (
        <Badge
          variant="outline"
          className={`shrink-0 font-mono tracking-wide ${task ? CLICKABLE : ""}`}
          title={
            (isDocument ? "Documento de la tarea" : "Tarea") + (task ? " · Abrir la tarea" : "")
          }
          render={
            task ? (
              <Link
                to="/projects/$projectId/tasks/$taskNumber"
                params={{ projectId: task.projectId, taskNumber: String(task.number) }}
                search={{ tab: "documents" }}
              />
            ) : undefined
          }
        >
          <ListChecksIcon aria-hidden />
          {taskIdentifier}
        </Badge>
      )}
    </span>
  )
}
