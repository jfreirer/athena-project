import { useMemo, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import {
  ArrowLeftIcon,
  BugIcon,
  ChatCircleIcon,
  ClockIcon,
  DotsThreeIcon,
  FilesIcon,
  InfoIcon,
  ListChecksIcon,
  MagnifyingGlassIcon,
  PencilSimpleIcon,
  PlusIcon,
  SparkleIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { DatePicker } from "@/components/date-picker"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { HEADER_MARK } from "@/components/page-header"
import { TabCount } from "@/components/tab-count"
import { useResolutionSuggestions } from "@/hooks/queries/bug-resolution/use-bug-resolution"
import { useDocumentCount } from "@/hooks/queries/documents/use-documents"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import { useTask } from "@/hooks/queries/tasks/use-task"
import {
  useCreateTask,
  useDeleteTask,
  useUpdateTask,
} from "@/hooks/queries/tasks/use-task-mutations"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import { useUrlTab } from "@/hooks/use-url-tab"
import { formatDuration, parseDuration } from "@/lib/duration"
import { formatDate, formatDay } from "@/lib/format"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import {
  isOverdue,
  parseTaskNumber,
  TASK_TYPE_LABELS,
  taskTypeWords,
  userDisplayName,
} from "@/services/tasks/tasks.mappers"
import { getTaskErrorMessage } from "@/services/tasks/tasks.service"
import type { Task, TaskUpdateInput } from "@/services/tasks/tasks.types"
import { useCurrentProject, useProjectPermissions } from "../projects/project-context"
import {
  TaskPriorityLabel,
  TaskProgress,
  TaskStatusLabel,
  TaskTypeIcon
} from "./task-badges"
import {
  TaskAssigneeSelect,
  TaskEpicSelect,
  TaskPrioritySelect,
  TaskStatusSelect,
} from "./task-field-selects"
import { TaskActivityTab } from "../comments/task-activity-tab"
import { BugDetailsSection, BugSeverityField } from "./bug-details-section"
import { DocumentsBrowser } from "../documents/documents-browser"
import { BugResolutionDialog } from "./bug-resolution"
import { BugResolutionPanel } from "./bug-resolution-panel"
import { closesBug } from "./bug-closing"
import { EstimateSuggestionButton } from "./estimate-suggestion-button"
import { TaskFormSheet } from "./task-form-sheet"
import { TASK_TABS } from "./task-tabs"
import { TaskTimeTab, TimeProgress } from "./task-time-tab"
import { TaskRow } from "./task-row"

/** Children listed on the page: tasks of an epic, subtasks of a task. */
const CHILDREN_SIZE = 100

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404

type Update = (input: TaskUpdateInput, options?: { onSuccess?: () => void }) => void

/** The title, editable in place: click (or "Editar") to change it, Enter saves, Esc cancels. */
function TaskTitle({ task, editable, update, saving }: {
  task: Task
  editable: boolean
  update: Update
  saving: boolean
}) {
  const [draft, setDraft] = useState<string | null>(null)

  if (draft === null) {
    return (
      <h1 className="text-xl font-semibold break-words">
        {editable ? (
          <button
            type="button"
            className="-mx-1 rounded-xl px-1 text-left hover:bg-muted/60"
            onClick={() => setDraft(task.title)}
            title="Editar título"
          >
            {task.title}
          </button>
        ) : (
          task.title
        )}
      </h1>
    )
  }

  const title = draft.trim()
  const invalid = title.length === 0 || title.length > 255
  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (invalid) return
    if (title === task.title) return setDraft(null)
    update({ title }, { onSuccess: () => setDraft(null) })
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-2">
      <Input
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={(event: KeyboardEvent) => event.key === "Escape" && setDraft(null)}
        aria-label="Título"
        aria-invalid={invalid}
        maxLength={255}
        autoFocus
        className="h-9 text-base font-semibold"
      />
      <div className="flex gap-2">
        <Button type="submit" size="sm" disabled={invalid || saving}>
          {saving && <Spinner data-icon="inline-start" />}
          Guardar
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => setDraft(null)}>
          Cancelar
        </Button>
      </div>
    </form>
  )
}

function TaskDescription({ task, editable, update, saving }: {
  task: Task
  editable: boolean
  update: Update
  saving: boolean
}) {
  const [draft, setDraft] = useState<string | null>(null)

  if (draft !== null) {
    const onSubmit = (event: FormEvent) => {
      event.preventDefault()
      const description = draft.trim() || null
      if (description === task.description) return setDraft(null)
      update({ description }, { onSuccess: () => setDraft(null) })
    }
    return (
      <form onSubmit={onSubmit} className="flex flex-col gap-2">
        <Textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => event.key === "Escape" && setDraft(null)}
          aria-label="Descripción"
          maxLength={20000}
          autoFocus
          className="min-h-40"
        />
        <div className="flex gap-2">
          <Button type="submit" size="sm" disabled={saving}>
            {saving && <Spinner data-icon="inline-start" />}
            Guardar
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => setDraft(null)}>
            Cancelar
          </Button>
        </div>
      </form>
    )
  }

  return (
    <section className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-medium">Descripción</h2>
        {editable && (
          <Button variant="ghost" size="sm" onClick={() => setDraft(task.description ?? "")}>
            <PencilSimpleIcon data-icon="inline-start" />
            Editar
          </Button>
        )}
      </div>
      {task.description ? (
        <p className="text-sm whitespace-pre-wrap">{task.description}</p>
      ) : editable ? (
        <button
          type="button"
          onClick={() => setDraft("")}
          className="rounded-2xl border border-dashed px-3 py-4 text-left text-sm text-muted-foreground hover:bg-muted/40"
        >
          Añade una descripción…
        </button>
      ) : (
        <p className="text-sm text-muted-foreground">Sin descripción.</p>
      )}
    </section>
  )
}

/** Inline "add subtask": type a title and press Enter. */
function QuickAddSubtask({ projectId, task }: { projectId: string; task: Task }) {
  const createTask = useCreateTask(projectId)
  const [title, setTitle] = useState("")

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    const value = title.trim()
    if (!value) return
    createTask.mutate(
      { type: "subtask", title: value, parentNumber: task.number },
      { onSuccess: () => setTitle("") },
    )
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-1 px-3 py-2">
      <div className="flex items-center gap-2">
        <PlusIcon className="size-4 text-muted-foreground" aria-hidden />
        <Input
          value={title}
          onChange={(event) => {
            setTitle(event.target.value)
            if (createTask.isError) createTask.reset()
          }}
          placeholder="Añadir subtarea y pulsar Enter"
          aria-label={`Nueva subtarea de ${task.identifier}`}
          maxLength={255}
          disabled={createTask.isPending}
          className="h-8"
        />
        {createTask.isPending && <Spinner />}
      </div>
      {createTask.isError && (
        <p className="pl-6 text-xs text-destructive">{getTaskErrorMessage(createTask.error)}</p>
      )}
    </form>
  )
}

/** Tasks of an epic, or subtasks of a task. */
function TaskChildren({ projectId, task, editable }: { projectId: string; task: Task; editable: boolean }) {
  const children = useTasks(projectId, {
    page: 1,
    pageSize: CHILDREN_SIZE,
    parentNumber: task.number,
  })
  const [creating, setCreating] = useState(false)
  const isEpic = task.type === "epic"
  // Stable: the form panel resets its form when its defaults change
  const defaults = useMemo(() => ({ type: "task" as const, epicNumber: task.number }), [task.number])

  return (
    <section className="flex flex-col gap-2">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <h2 className="text-sm font-medium">{isEpic ? "Tareas y bugs" : "Subtareas"}</h2>
          <TaskProgress done={task.doneChildCount} total={task.childCount} />
        </div>
        {isEpic && editable && (
          <Button variant="ghost" size="sm" onClick={() => setCreating(true)}>
            <PlusIcon data-icon="inline-start" />
            Nueva tarea
          </Button>
        )}
      </div>
      <div>
        {children.isPending ? (
          <div className="flex flex-col gap-2 p-3">
            <Skeleton className="h-6 w-full" />
            <Skeleton className="h-6 w-2/3" />
          </div>
        ) : children.isError ? (
          <p className="p-3 text-sm text-destructive">{getErrorMessage(children.error)}</p>
        ) : (
          <>
            {children.data.total === 0 && !(editable && !isEpic) && (
              <p className="px-3 py-3 text-sm text-muted-foreground">
                {isEpic ? "Esta épica todavía no tiene tareas ni bugs." : "Sin subtareas."}
              </p>
            )}
            {children.data.items.length > 0 && (
              <ul className="divide-y">
                {children.data.items.map((child) => (
                  <TaskRow key={child.id} projectId={projectId} task={child} editable={editable} />
                ))}
              </ul>
            )}
            {children.data.total > children.data.items.length && (
              <p className="px-3 py-2 text-xs text-muted-foreground">
                Mostrando {children.data.items.length} de {children.data.total}.
              </p>
            )}
            {editable && !isEpic && (
              <div className={cn(children.data.items.length > 0 && "border-t")}>
                <QuickAddSubtask projectId={projectId} task={task} />
              </div>
            )}
          </>
        )}
      </div>
      {isEpic && (
        <TaskFormSheet
          projectId={projectId}
          open={creating}
          onOpenChange={setCreating}
          defaults={defaults}
        />
      )}
    </section>
  )
}

function Property({ label, htmlFor, children }: { label: string; htmlFor?: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[6.5rem_1fr] items-center gap-2 text-sm">
      <label htmlFor={htmlFor} className="text-xs text-muted-foreground">
        {label}
      </label>
      <div className="min-w-0">{children}</div>
    </div>
  )
}

/**
 * Estimate as a duration ("1h 30m", "1.5h", "90m"...), saved when leaving the field.
 * Empty clears it; an invalid value goes back to the saved one.
 */
function EstimateInput({
  id,
  value,
  onChange,
}: {
  id: string
  value: number | null
  onChange: (minutes: number | null) => void
}) {
  const saved = value !== null ? formatDuration(value) : ""
  return (
    <Input
      id={id}
      // Remount when the saved value changes, so the field shows it
      key={saved}
      defaultValue={saved}
      placeholder="Sin estimar (p. ej. 8h)"
      autoComplete="off"
      onKeyDown={(event) => event.key === "Enter" && event.currentTarget.blur()}
      onBlur={(event) => {
        const text = event.target.value.trim()
        const minutes = text ? parseDuration(text) : null
        if (text && minutes === null) {
          toast.add({
            type: "error",
            title: "Estimación no válida",
            description: "Escribe una duración como 8h, 1h 30m o 90m.",
          })
          event.target.value = saved
          return
        }
        if (minutes !== value) onChange(minutes)
      }}
    />
  )
}

/**
 * Status, priority, assignee, due date and parent (two columns on wide screens), and
 * who created it and when. Editable in place for contributors.
 */
function TaskProperties({ projectId, task, editable, update, saving }: {
  projectId: string
  task: Task
  editable: boolean
  update: Update
  saving: boolean
}) {
  const workflow = useWorkflow(projectId)
  // A bug moved to a finished status: ask how it was resolved before saving
  const [closingTo, setClosingTo] = useState<string | null>(null)
  const changeStatus = (statusId: string) => {
    if (closesBug(task, statusId, workflow.data)) {
      setClosingTo(statusId)
      return
    }
    update({ statusId })
  }
  const members = useProjectMembers(projectId)
  const reporter = members.data?.find((member) => member.id === task.createdBy)
  const parentLink = task.parent && (
    <Link
      to="/projects/$projectId/tasks/$taskNumber"
      params={{ projectId, taskNumber: String(task.parent.number) }}
      className="inline-flex max-w-full min-w-0 items-center gap-1.5 hover:underline"
    >
      <TaskTypeIcon type={task.parent.type} className="size-3.5" />
      <span className="font-mono text-xs text-muted-foreground">{task.parent.identifier}</span>
      <span className="truncate">{task.parent.title}</span>
    </Link>
  )

  return (
    <section className="flex flex-col gap-3" aria-labelledby="task-properties-title">
      <h2 id="task-properties-title" className="text-sm font-medium">
        Detalles
      </h2>
      <div className="grid gap-x-8 gap-y-3 md:grid-cols-2">
        <Property label="Estado" htmlFor="task-detail-status">
          {editable ? (
            <TaskStatusSelect
              id="task-detail-status"
              projectId={projectId}
              current={task.status}
              value={task.status.id}
              onChange={changeStatus}
            />
          ) : (
            <TaskStatusLabel status={task.status} />
          )}
          {task.bug && closingTo && (
            <BugResolutionDialog
              bug={task.bug}
              open
              saving={saving}
              onCancel={() => setClosingTo(null)}
              onConfirm={(bug) =>
                update(
                  bug ? { statusId: closingTo, bug } : { statusId: closingTo },
                  { onSuccess: () => setClosingTo(null) },
                )
              }
            />
          )}
        </Property>
        <Property label="Prioridad" htmlFor="task-detail-priority">
          {editable ? (
            <TaskPrioritySelect
              id="task-detail-priority"
              value={task.priority}
              onChange={(priority) => update({ priority })}
            />
          ) : (
            <TaskPriorityLabel priority={task.priority} />
          )}
        </Property>
        <Property label="Responsable" htmlFor="task-detail-assignee">
          {editable ? (
            <TaskAssigneeSelect
              id="task-detail-assignee"
              projectId={projectId}
              value={task.assignee?.id ?? null}
              onChange={(assigneeId) => update({ assigneeId })}
            />
          ) : task.assignee ? (
            userDisplayName(task.assignee)
          ) : (
            <span className="text-muted-foreground">Sin asignar</span>
          )}
        </Property>
        <Property label="Fecha límite" htmlFor="task-detail-due-date">
          {editable ? (
            <DatePicker
              id="task-detail-due-date"
              value={task.dueDate}
              onChange={(dueDate) => update({ dueDate })}
              placeholder="Sin fecha"
              clearable
              className={cn(isOverdue(task.dueDate, task.status.category) && "text-destructive")}
            />
          ) : task.dueDate ? (
            <span className={cn(isOverdue(task.dueDate, task.status.category) && "text-destructive")}>
              {formatDay(task.dueDate)}
            </span>
          ) : (
            <span className="text-muted-foreground">Sin fecha</span>
          )}
        </Property>
        {(task.type === "task" || task.type === "bug") && (
          <Property label="Épica" htmlFor="task-detail-epic">
            {editable ? (
              <TaskEpicSelect
                id="task-detail-epic"
                projectId={projectId}
                value={task.parent?.number ?? null}
                onChange={(parentNumber) => update({ parentNumber })}
              />
            ) : (
              (parentLink ?? <span className="text-muted-foreground">Sin épica</span>)
            )}
          </Property>
        )}
        {task.type === "subtask" && (
          <Property label={task.parent?.type === "bug" ? "Bug" : "Tarea"}>{parentLink}</Property>
        )}
        {(task.type === "task" || task.type === "bug") && (
          <Property label="Estimación" htmlFor="task-detail-estimate">
            {editable ? (
              <div className="flex gap-2">
                <EstimateInput
                  id="task-detail-estimate"
                  value={task.estimateMinutes}
                  onChange={(estimateMinutes) => update({ estimateMinutes })}
                />
                <EstimateSuggestionButton
                  projectId={projectId}
                  getDraft={() => ({
                    type: task.type as "task" | "bug",
                    title: task.title,
                    description: task.description,
                    stepsToReproduce: task.bug?.stepsToReproduce,
                    environment: task.bug?.environment,
                    taskId: task.id,
                  })}
                  onUse={(estimateMinutes) => update({ estimateMinutes })}
                />
              </div>
            ) : task.estimateMinutes !== null ? (
              formatDuration(task.estimateMinutes)
            ) : (
              <span className="text-muted-foreground">Sin estimar</span>
            )}
          </Property>
        )}
        {task.type === "epic" && (
          <Property label="Estimación">
            {task.totalEstimateMinutes !== null ? (
              <span title="Suma de sus tareas y bugs">{formatDuration(task.totalEstimateMinutes)}</span>
            ) : (
              <span className="text-muted-foreground">Sin estimar</span>
            )}
          </Property>
        )}
        <Property label="Registrado">
          <TimeProgress logged={task.loggedMinutes} estimate={task.totalEstimateMinutes} />
        </Property>
      </div>
      <p className="mt-1 text-xs text-muted-foreground">
        Creada el {formatDate(task.createdAt)}
        {reporter ? ` por ${userDisplayName(reporter)}` : ""} · Actualizada el{" "}
        {formatDate(task.updatedAt)}
      </p>
    </section>
  )
}

/**
 * An epic, task or subtask of the current project. Rendered with `key={taskNumber}`:
 * moving to another task (e.g. its parent) starts with fresh editing state.
 */
export function TaskDetailPage({ projectId, taskNumber }: { projectId: string; taskNumber: string }) {
  const number = parseTaskNumber(taskNumber)
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const editable = can("tasks:write")
  const navigate = useNavigate()
  const task = useTask(projectId, number ?? 0, { enabled: number !== null })
  const updateTask = useUpdateTask(projectId)
  const deleteTask = useDeleteTask(projectId)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [tab, setTab] = useUrlTab(TASK_TABS)
  // The proposals of the AI for a bug: the panel of its tab reads the same query
  const proposals = useResolutionSuggestions(projectId, number ?? 0, {
    enabled: number !== null && !!task.data?.bug,
  })
  const documentCount = useDocumentCount(
    task.data ? { scope: "task", projectId, taskId: task.data.id } : null,
  )

  const backToBacklog = (
    <Button
      variant="ghost"
      size="sm"
      className="-ml-2"
      nativeButton={false}
      render={<Link to="/projects/$projectId" params={{ projectId }} />}
    >
      <ArrowLeftIcon data-icon="inline-start" />
      {project.name}
    </Button>
  )

  if (number === null || (task.isError && isNotFound(task.error))) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <TaskTypeIcon type="task" className="size-5" />
            </EmptyMedia>
            <EmptyTitle>Tarea no encontrada</EmptyTitle>
            <EmptyDescription>
              {number === null
                ? "La dirección no corresponde a ninguna tarea."
                : `${project.key}-${number} no existe en ${project.name}. Puede que se haya eliminado.`}
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button
              variant="outline"
              nativeButton={false}
              render={<Link to="/projects/$projectId" params={{ projectId }} />}
            >
              Volver al backlog
            </Button>
          </EmptyContent>
        </Empty>
      </div>
    )
  }

  if (task.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-7 w-96 max-w-full" />
        <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
          <Skeleton className="h-48 rounded-xl" />
          <Skeleton className="h-64 rounded-xl" />
        </div>
      </div>
    )
  }

  if (task.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <div>{backToBacklog}</div>
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar la tarea</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(task.error)}
            <Button variant="outline" size="sm" onClick={() => void task.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      </div>
    )
  }

  const current = task.data
  const update: Update = (input, options) =>
    updateTask.mutate({ number: current.number, input }, { onSuccess: options?.onSuccess })

  const onDelete = () =>
    deleteTask.mutate(current.number, {
      onSuccess: () => {
        toast.add({
          type: "success",
          title: taskTypeWords(current.type).deleted,
          description: `${current.identifier} · ${current.title}`,
        })
        // Back to where it lived: its parent, or the backlog
        if (current.parent) {
          void navigate({
            to: "/projects/$projectId/tasks/$taskNumber",
            params: { projectId, taskNumber: String(current.parent.number) },
            // Back to the list it was in
            search: { tab: "children" },
          })
        } else {
          void navigate({ to: "/projects/$projectId", params: { projectId } })
        }
      },
      onSettled: () => setConfirmDelete(false),
    })

  /** Title, description and properties (status, priority, dates...), in one card. */
  const general = (
    <Card variant="flat" className="max-w-4xl">
      <CardContent className="flex flex-col gap-6">
        <div className="flex flex-col gap-3">
          <div className={HEADER_MARK}>
            <TaskTitle
              task={current}
              editable={editable}
              update={update}
              saving={updateTask.isPending}
            />
          </div>
          {current.bug && (
            <BugSeverityField bug={current.bug} editable={editable} update={update} />
          )}
        </div>
        <TaskDescription
          task={current}
          editable={editable}
          update={update}
          saving={updateTask.isPending}
        />
        <Separator />
        <TaskProperties
          projectId={projectId}
          task={current}
          editable={editable}
          update={update}
          saving={updateTask.isPending}
        />
      </CardContent>
    </Card>
  )

  // Tabs this item has (a `?tab=` of another type falls back to the general information)
  const hasChildren = current.type !== "subtask"
  const activeTab =
    ((tab === "bug" || tab === "proposals") && !current.bug) || (tab === "children" && !hasChildren)
      ? "info"
      : tab
  const loggedNote = current.loggedMinutes
    ? ` Se perderán ${formatDuration(current.loggedMinutes)} registradas.`
    : ""

  const deleteDescription =
    current.type === "epic"
      ? current.childCount
        ? "Sus tareas y bugs se conservarán, pero quedarán fuera de cualquier épica. Esta acción no se puede deshacer."
        : "Esta acción no se puede deshacer."
      : current.childCount
        ? `También se eliminará${current.childCount === 1 ? " su subtarea" : `n sus ${current.childCount} subtareas`}.${loggedNote} Esta acción no se puede deshacer.`
        : `${loggedNote.trim()} Esta acción no se puede deshacer.`.trim()

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <div>{backToBacklog}</div>

      <div className="flex items-center justify-between gap-4">
        <div className="flex min-w-0 items-center gap-2 text-sm text-muted-foreground">
          <TaskTypeIcon type={current.type} />
          <span>{TASK_TYPE_LABELS[current.type]}</span>
          <span className="font-mono font-medium text-foreground">{current.identifier}</span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" nativeButton={false} render={<Link to="/search" />}>
            <MagnifyingGlassIcon data-icon="inline-start" />
            Buscar contexto
          </Button>
          {can("tasks:delete") && (
            <DropdownMenu>
              <DropdownMenuTrigger
                render={<Button variant="outline" size="icon" aria-label="Más acciones" />}
              >
                <DotsThreeIcon />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-fit">
                <DropdownMenuGroup>
                  <DropdownMenuItem variant="destructive" onClick={() => setConfirmDelete(true)}>
                    <TrashIcon />
                    Eliminar {TASK_TYPE_LABELS[current.type].toLowerCase()}
                  </DropdownMenuItem>
                </DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          )}
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={(value) => setTab(value)} className="gap-4">
        <TabsList variant="line" className="w-full justify-start">
          <TabsTrigger value="info" className="flex-none">
            <InfoIcon />
            Información general
          </TabsTrigger>
          {current.bug && (
            <TabsTrigger value="bug" className="flex-none">
              <BugIcon />
              Datos del bug
            </TabsTrigger>
          )}
          {current.bug && (
            <TabsTrigger value="proposals" className="flex-none">
              <SparkleIcon className="text-ai" />
              Propuestas
              <TabCount value={proposals.data?.length} />
            </TabsTrigger>
          )}
          {hasChildren && (
            <TabsTrigger value="children" className="flex-none">
              <ListChecksIcon />
              {current.type === "epic" ? "Tareas y bugs" : "Subtareas"}
              <TabCount value={current.childCount} />
            </TabsTrigger>
          )}
          <TabsTrigger value="activity" className="flex-none">
            <ChatCircleIcon />
            Actividad
            <TabCount value={current.commentCount} />
          </TabsTrigger>
          <TabsTrigger value="time" className="flex-none">
            <ClockIcon />
            Horas
            <TabCount value={current.loggedMinutes}>{formatDuration(current.loggedMinutes)}</TabCount>
          </TabsTrigger>
          <TabsTrigger value="documents" className="flex-none">
            <FilesIcon />
            Documentos
            <TabCount value={documentCount.data} />
          </TabsTrigger>
        </TabsList>
        {/* Keep the page's font size (the panel defaults to text-xs) */}
        <TabsContent value="info" className="[font-size:inherit] [line-height:inherit]">
          {general}
        </TabsContent>
        {current.bug && (
          <TabsContent value="bug" className="max-w-4xl [font-size:inherit] [line-height:inherit]">
            <BugDetailsSection
              bug={current.bug}
              editable={editable}
              update={update}
              saving={updateTask.isPending}
            />
          </TabsContent>
        )}
        {current.bug && (
          <TabsContent
            value="proposals"
            className="max-w-4xl [font-size:inherit] [line-height:inherit]"
          >
            <BugResolutionPanel projectId={projectId} task={current} canRequest={editable} />
          </TabsContent>
        )}
        {hasChildren && (
          <TabsContent
            value="children"
            className="max-w-4xl [font-size:inherit] [line-height:inherit]"
          >
            <TaskChildren projectId={projectId} task={current} editable={editable} />
          </TabsContent>
        )}
        <TabsContent value="activity" className="[font-size:inherit] [line-height:inherit]">
          <TaskActivityTab
            projectId={projectId}
            projectKey={project.key}
            task={current}
            canComment={editable}
            canManageAll={can("project:manage")}
          />
        </TabsContent>
        <TabsContent
          value="documents"
          className="max-w-4xl [font-size:inherit] [line-height:inherit]"
        >
          <DocumentsBrowser
            container={{ scope: "task", projectId, taskId: current.id }}
            canWrite={editable}
          />
        </TabsContent>
        <TabsContent value="time" className="[font-size:inherit] [line-height:inherit]">
          <TaskTimeTab
            projectId={projectId}
            task={current}
            editable={editable}
            canManageAll={can("project:manage")}
          />
        </TabsContent>
      </Tabs>

      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={`¿Eliminar ${current.identifier}?`}
        description={deleteDescription}
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteTask.isPending}
      />
    </div>
  )
}
