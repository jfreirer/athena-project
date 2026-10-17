import { useState } from "react"
import {
  ArrowDownIcon,
  ArrowUpIcon,
  DotsThreeIcon,
  FlowArrowIcon,
  PencilSimpleIcon,
  PlusIcon,
  StarIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import {
  useDeleteStatus,
  useReorderStatuses,
  useReplaceTransitions,
  useUpdateStatus,
} from "@/hooks/queries/workflows/use-workflow-mutations"
import { plural } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import { STATUS_CATEGORY_LABELS, transitionKey } from "@/services/workflows/workflows.mappers"
import type { Transition, Workflow, WorkflowStatus } from "@/services/workflows/workflows.types"
import { TaskStatusIcon } from "../tasks/task-badges"
import { useCurrentProject, useProjectPermissions } from "./project-context"
import { DeleteStatusDialog } from "./delete-status-dialog"
import { StatusFormSheet } from "./status-form-sheet"

type Selection = { status?: WorkflowStatus; open: boolean }

interface StatusListProps {
  projectId: string
  workflow: Workflow
  editable: boolean
  onEdit: (status: WorkflowStatus) => void
  onDelete: (status: WorkflowStatus) => void
}

/** The statuses in board order, with their category, initial mark and task count. */
function StatusList({ projectId, workflow, editable, onEdit, onDelete }: StatusListProps) {
  const reorder = useReorderStatuses(projectId)
  const updateStatus = useUpdateStatus(projectId)
  const { statuses } = workflow

  const moveStatus = (index: number, offset: -1 | 1) => {
    const ids = statuses.map((status) => status.id)
    ;[ids[index], ids[index + offset]] = [ids[index + offset], ids[index]]
    reorder.mutate(ids)
  }

  return (
    <ol className="divide-y rounded-xl border">
      {statuses.map((status, index) => (
        <li key={status.id} className="flex items-center gap-3 px-3 py-2">
          <span className="w-5 text-right text-xs text-muted-foreground tabular-nums">
            {index + 1}
          </span>
          <TaskStatusIcon category={status.category} className="size-4" />
          <div className="flex min-w-0 flex-1 flex-col">
            <span className="flex items-center gap-2 truncate text-sm font-medium">
              {status.name}
              {status.isInitial && <Badge variant="secondary">Inicial</Badge>}
            </span>
            <span className="text-xs text-muted-foreground">
              {STATUS_CATEGORY_LABELS[status.category]} ·{" "}
              {plural(status.taskCount, "tarea", "tareas")}
            </span>
          </div>
          {editable && (
            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label={`Subir ${status.name}`}
                disabled={index === 0 || reorder.isPending}
                onClick={() => moveStatus(index, -1)}
              >
                <ArrowUpIcon />
              </Button>
              <Button
                variant="ghost"
                size="icon-sm"
                aria-label={`Bajar ${status.name}`}
                disabled={index === statuses.length - 1 || reorder.isPending}
                onClick={() => moveStatus(index, 1)}
              >
                <ArrowDownIcon />
              </Button>
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={
                    <Button variant="ghost" size="icon-sm" aria-label={`Acciones para ${status.name}`} />
                  }
                >
                  <DotsThreeIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-fit">
                  <DropdownMenuGroup>
                    <DropdownMenuItem onClick={() => onEdit(status)}>
                      <PencilSimpleIcon />
                      Editar
                    </DropdownMenuItem>
                    {!status.isInitial && (
                      <DropdownMenuItem
                        onClick={() =>
                          updateStatus.mutate(
                            { statusId: status.id, input: { isInitial: true } },
                            {
                              onSuccess: () =>
                                toast.add({
                                  type: "success",
                                  title: "Estado inicial actualizado",
                                  description: `Las tareas nuevas empezarán en «${status.name}».`,
                                }),
                            },
                          )
                        }
                      >
                        <StarIcon />
                        Marcar como inicial
                      </DropdownMenuItem>
                    )}
                  </DropdownMenuGroup>
                  {!status.isInitial && (
                    <>
                      <DropdownMenuSeparator />
                      <DropdownMenuGroup>
                        <DropdownMenuItem variant="destructive" onClick={() => onDelete(status)}>
                          <TrashIcon />
                          Eliminar
                        </DropdownMenuItem>
                      </DropdownMenuGroup>
                    </>
                  )}
                </DropdownMenuContent>
              </DropdownMenu>
            </div>
          )}
        </li>
      ))}
    </ol>
  )
}

/**
 * Allowed transitions as a matrix: row = current status, column = target status.
 * Changes are kept locally until saved (the whole set is replaced at once).
 */
function TransitionsMatrix({
  projectId,
  workflow,
  editable,
}: {
  projectId: string
  workflow: Workflow
  editable: boolean
}) {
  const replaceTransitions = useReplaceTransitions(projectId)
  const saved = new Set(workflow.transitions.map((t) => transitionKey(t.fromId, t.toId)))
  // Local edits on top of the saved set; dropped once saved (the refetch brings them)
  const [draft, setDraft] = useState<Set<string> | null>(null)
  const current = draft ?? saved
  const { statuses } = workflow
  const dirty = draft !== null && (draft.size !== saved.size || [...draft].some((key) => !saved.has(key)))

  const toggle = (fromId: string, toId: string, checked: boolean) => {
    const next = new Set(current)
    const key = transitionKey(fromId, toId)
    if (checked) next.add(key)
    else next.delete(key)
    setDraft(next)
  }

  const setAll = (checked: boolean) =>
    setDraft(
      new Set(
        checked
          ? statuses.flatMap((a) =>
              statuses.filter((b) => b.id !== a.id).map((b) => transitionKey(a.id, b.id)),
            )
          : [],
      ),
    )

  const save = () => {
    const transitions: Transition[] = statuses.flatMap((from) =>
      statuses
        .filter((to) => to.id !== from.id && current.has(transitionKey(from.id, to.id)))
        .map((to) => ({ fromId: from.id, toId: to.id })),
    )
    replaceTransitions.mutate(transitions, {
      onSuccess: () => {
        setDraft(null)
        toast.add({ type: "success", title: "Transiciones guardadas" })
      },
    })
  }

  // Statuses no task can leave, or reach (besides being created there)
  const deadEnds = statuses.filter(
    (status) => !statuses.some((to) => current.has(transitionKey(status.id, to.id))),
  )
  const unreachable = statuses.filter(
    (status) =>
      !status.isInitial && !statuses.some((from) => current.has(transitionKey(from.id, status.id))),
  )

  return (
    <div className="flex flex-col gap-3">
      <div className="overflow-x-auto rounded-xl border">
        <table className="w-full text-sm">
          <caption className="sr-only">
            Transiciones permitidas: desde el estado de cada fila hacia el de cada columna
          </caption>
          <thead>
            <tr className="border-b">
              <th scope="col" className="px-3 py-2 text-left text-xs font-normal text-muted-foreground">
                Desde ↓ / Hacia →
              </th>
              {statuses.map((to) => (
                <th key={to.id} scope="col" className="px-3 py-2 text-center text-xs font-medium">
                  <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
                    <TaskStatusIcon category={to.category} />
                    {to.name}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {statuses.map((from) => (
              <tr key={from.id} className="border-b last:border-0">
                <th scope="row" className="px-3 py-2 text-left text-xs font-medium whitespace-nowrap">
                  <span className="inline-flex items-center gap-1.5">
                    <TaskStatusIcon category={from.category} />
                    {from.name}
                  </span>
                </th>
                {statuses.map((to) => (
                  <td key={to.id} className={cn("px-3 py-2 text-center", from.id === to.id && "bg-muted/40")}>
                    {from.id === to.id ? (
                      <span className="text-muted-foreground" aria-hidden>
                        —
                      </span>
                    ) : (
                      <Checkbox
                        className="mx-auto"
                        checked={current.has(transitionKey(from.id, to.id))}
                        onCheckedChange={(checked) => toggle(from.id, to.id, checked)}
                        disabled={!editable || replaceTransitions.isPending}
                        aria-label={`De ${from.name} a ${to.name}`}
                      />
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {(deadEnds.length > 0 || unreachable.length > 0) && (
        <Alert>
          <WarningCircleIcon />
          <AlertTitle>Revisa el flujo</AlertTitle>
          <AlertDescription className="flex flex-col gap-1">
            {deadEnds.length > 0 && (
              <span>
                Las tareas no podrán salir de: {deadEnds.map((status) => `«${status.name}»`).join(", ")}.
              </span>
            )}
            {unreachable.length > 0 && (
              <span>
                Ninguna tarea podrá llegar a:{" "}
                {unreachable.map((status) => `«${status.name}»`).join(", ")} (salvo creándola ahí).
              </span>
            )}
          </AlertDescription>
        </Alert>
      )}

      {editable && (
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => setAll(true)}>
            Permitir todas
          </Button>
          <Button variant="outline" size="sm" onClick={() => setAll(false)}>
            Quitar todas
          </Button>
          <div className="ml-auto flex items-center gap-2">
            {dirty && <span className="text-xs text-muted-foreground">Cambios sin guardar</span>}
            <Button variant="ghost" size="sm" disabled={!dirty} onClick={() => setDraft(null)}>
              Descartar
            </Button>
            <Button size="sm" disabled={!dirty || replaceTransitions.isPending} onClick={save}>
              {replaceTransitions.isPending && <Spinner data-icon="inline-start" />}
              Guardar transiciones
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}

/**
 * Workflow of the current project: its statuses (board columns) and the allowed
 * transitions between them. Everyone sees it; project admins change it.
 */
export function ProjectWorkflowPage() {
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const editable = can("workflow:manage")
  const workflow = useWorkflow(project.id)
  const deleteStatus = useDeleteStatus(project.id)

  const [creating, setCreating] = useState(false)
  // The selected status outlives `open` so panels and dialogs keep their content while closing
  const [editing, setEditing] = useState<Selection>({ open: false })
  const [deleting, setDeleting] = useState<Selection>({ open: false })

  const onDelete = (moveTasksTo: string | undefined) => {
    const status = deleting.status
    if (!status) return
    deleteStatus.mutate(
      { statusId: status.id, moveTasksTo },
      {
        onSuccess: () => {
          toast.add({ type: "success", title: "Estado eliminado", description: status.name })
          setDeleting((current) => ({ ...current, open: false }))
        },
      },
    )
  }

  if (workflow.isPending) {
    return (
      <div className="flex flex-col gap-3">
        <Skeleton className="h-48 rounded-xl" />
        <Skeleton className="h-48 rounded-xl" />
      </div>
    )
  }

  if (workflow.isError) {
    return (
      <Alert variant="destructive">
        <WarningCircleIcon />
        <AlertTitle>No se pudo cargar el flujo de trabajo</AlertTitle>
        <AlertDescription className="flex flex-col items-start gap-2">
          {getErrorMessage(workflow.error)}
          <Button variant="outline" size="sm" onClick={() => void workflow.refetch()}>
            Reintentar
          </Button>
        </AlertDescription>
      </Alert>
    )
  }

  return (
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,26rem)_minmax(0,1fr)]">
      <section className="flex flex-col gap-3" aria-labelledby="workflow-statuses">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h2 id="workflow-statuses" className="text-sm font-medium">
              Estados
            </h2>
            <p className="text-xs text-muted-foreground">
              En el orden de las columnas del tablero. La categoría indica si cuentan como
              terminados.
            </p>
          </div>
          {editable && (
            <Button size="sm" onClick={() => setCreating(true)}>
              <PlusIcon data-icon="inline-start" />
              Nuevo estado
            </Button>
          )}
        </div>
        <StatusList
          projectId={project.id}
          workflow={workflow.data}
          editable={editable}
          onEdit={(status) => setEditing({ status, open: true })}
          onDelete={(status) => {
            deleteStatus.reset()
            setDeleting({ status, open: true })
          }}
        />
      </section>

      <section className="flex flex-col gap-3" aria-labelledby="workflow-transitions">
        <div>
          <h2 id="workflow-transitions" className="flex items-center gap-2 text-sm font-medium">
            <FlowArrowIcon className="size-4" />
            Transiciones
          </h2>
          <p className="text-xs text-muted-foreground">
            A qué estados puede pasar una tarea desde cada estado. Se aplican a todo el mundo,
            también a los administradores.
          </p>
        </div>
        <TransitionsMatrix
          // A new set of statuses starts a fresh draft
          key={workflow.data.statuses.map((status) => status.id).join()}
          projectId={project.id}
          workflow={workflow.data}
          editable={editable}
        />
      </section>

      <StatusFormSheet projectId={project.id} open={creating} onOpenChange={setCreating} />
      <StatusFormSheet
        projectId={project.id}
        open={editing.open}
        onOpenChange={(open) => setEditing((current) => ({ ...current, open }))}
        status={editing.status}
      />
      <DeleteStatusDialog
        projectId={project.id}
        open={deleting.open}
        onOpenChange={(open) => setDeleting((current) => ({ ...current, open }))}
        status={deleting.status}
        statuses={workflow.data.statuses}
        onConfirm={onDelete}
        pending={deleteStatus.isPending}
        error={deleteStatus.error}
      />
    </div>
  )
}
