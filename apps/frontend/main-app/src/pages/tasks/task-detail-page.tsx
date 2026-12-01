import { useMemo, useState, type FormEvent, type ReactNode } from "react"
import { Link, useNavigate } from "@tanstack/react-router"
import { ArrowLeftIcon, AtIcon, ChatCircleIcon, ClockIcon, DotsThreeIcon, FilesIcon, GraphIcon, ListChecksIcon, PencilSimpleIcon, PlusIcon, SparkleIcon, TrashIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { PageHeader } from "@/components/page-header"
import { TabCount } from "@/components/tab-count"
import { useResolutionSuggestions } from "@/hooks/queries/bug-resolution/use-bug-resolution"
import { useDocumentCount } from "@/hooks/queries/documents/use-documents"
import { Button } from "@/components/ui/button"
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuTrigger, DropdownMenuSeparator } from "@/components/ui/dropdown-menu"
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { toast } from "@/components/ui/toast"
import { useTask } from "@/hooks/queries/tasks/use-task"
import { useCreateTask, useDeleteTask } from "@/hooks/queries/tasks/use-task-mutations"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"
import { useUrlTab } from "@/hooks/use-url-tab"
import { formatDuration } from "@/lib/duration"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import { parseTaskNumber, TASK_TYPE_LABELS, taskTypeWords } from "@/services/tasks/tasks.mappers"
import { getTaskErrorMessage } from "@/services/tasks/tasks.service"
import type { Task } from "@/services/tasks/tasks.types"
import { useCurrentProject, useProjectPermissions } from "../projects/project-context"
import { BugSeverityBadge, TaskAssigneeAvatar, TaskPriorityLabel, TaskProgress, TaskStatusLabel, TaskTypeIcon } from "./task-badges"
import { TaskActivityTab } from "../comments/task-activity-tab"
import { BugDetailsSection } from "./bug-details-section"
import { DocumentsBrowser } from "../documents/documents-browser"
import { BugResolutionPanel } from "./bug-resolution-panel"
import { MentionsPanel, RelatedPanel } from "./related-panel"
import { useTaskMentions } from "@/hooks/queries/mentions/use-mentions"
import { useRelatedItems } from "@/hooks/queries/related/use-related-items"
import { EstimateReviewNote } from "./estimate-review-note"
import { TaskFormSheet } from "./task-form-sheet"
import { TASK_TABS } from "./task-tabs"
import { TaskTimeTab } from "./task-time-tab"
import { TaskDueDate, TaskRow } from "./task-row"

/** Children listed on the page: tasks of an epic, subtasks of a task. */
const CHILDREN_SIZE = 100

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404


/** The title, editable in place: click (or "Editar") to change it, Enter saves, Esc cancels. */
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

/** One field of the summary: its name above its value. `wide`: a row of its own. */
function SummaryField({
  label,
  wide,
  children,
}: {
  label: string
  wide?: boolean
  children: ReactNode
}) {
  return (
    <div className={cn("flex min-w-0 flex-col gap-1", wide && "sm:col-span-full")}>
      <span className="text-xs text-muted-foreground">{label}</span>
      <div className="flex flex-wrap items-center gap-2 text-sm">{children}</div>
    </div>
  )
}

/** A group of fields, titled as its section of the form. */
function SummarySection({
  title,
  columns = 2,
  children,
}: {
  title?: string
  columns?: 2 | 3 | 4
  children: ReactNode
}) {
  return (
    <section className="flex flex-col gap-3">
      {title && <h3 className="text-xs font-medium">{title}</h3>}
      <div
        className={cn(
          "grid gap-4",
          columns === 4 ? "sm:grid-cols-4" : columns === 3 ? "sm:grid-cols-3" : "sm:grid-cols-2",
        )}
      >
        {children}
      </div>
    </section>
  )
}

/** Main data of the item, read only: it is edited from the form of the actions menu. */
function TaskSummary({ projectId, task }: { projectId: string; task: Task }) {
  const estimate = task.type === "epic" ? task.totalEstimateMinutes : task.estimateMinutes
  return (
    <div className="flex flex-col gap-6">
      <SummarySection columns={4}>
        <SummaryField label="Estado">
          <TaskStatusLabel status={task.status} />
        </SummaryField>
        <SummaryField label="Prioridad">
          <TaskPriorityLabel priority={task.priority} />
        </SummaryField>
        <SummaryField label="Responsable">
          <span className="inline-flex items-center gap-2">
            <TaskAssigneeAvatar assignee={task.assignee} />
            {task.assignee ? task.assignee.fullName?.trim() || task.assignee.email : "Sin asignar"}
          </span>
        </SummaryField>
        {task.dueDate && (
          <SummaryField label="Fecha límite">
            <TaskDueDate task={task} />
          </SummaryField>
        )}
        {task.bug && (
          <SummaryField label="Severidad">
            <BugSeverityBadge severity={task.bug.severity} />
          </SummaryField>
        )}
        {estimate ? (
          <SummaryField label="Estimación" wide>
            <span>{formatDuration(estimate)}</span>
            <EstimateReviewNote projectId={projectId} task={task} />
          </SummaryField>
        ) : null}
      </SummarySection>
    </div>
  )
}

export function TaskDetailPage({ projectId, taskNumber }: { projectId: string; taskNumber: string }) {
  const number = parseTaskNumber(taskNumber)
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const editable = can("tasks:write")
  const navigate = useNavigate()
  const task = useTask(projectId, number ?? 0, { enabled: number !== null })
  const deleteTask = useDeleteTask(projectId)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [editing, setEditing] = useState(false)
  const [tab, setTab] = useUrlTab(TASK_TABS)
  // The proposals of the AI for a bug: the panel of its tab reads the same query
  const proposals = useResolutionSuggestions(projectId, number ?? 0, {
    enabled: number !== null && !!task.data?.bug,
  })
  const documentCount = useDocumentCount(
    task.data ? { scope: "task", projectId, taskId: task.data.id } : null,
  )
  // The panels of "Relacionados" and "Menciones" read the same queries
  const related = useRelatedItems(projectId, task.data?.id ?? "", !!task.data)
  const mentions = useTaskMentions(projectId, task.data?.id ?? "", !!task.data)
  const relatedCount = related.data ? related.data.tasks.length + related.data.documents.length : 0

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

  // Tabs this item has (a `?tab=` of another type falls back to the first one)
  const hasChildren = current.type !== "subtask"
  const tabs = [
    ...(hasChildren ? ["children"] : []),
    "activity",
    "time",
    "documents",
    ...(current.bug ? ["proposals"] : []),
    "related",
    "mentions",
  ]
  const activeTab = tabs.includes(tab) ? tab : tabs[0]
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
      <PageHeader
        title={current.title}
        description={
          <span className="flex flex-col gap-2">
            <span className="flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-xs text-muted-foreground">
              <TaskTypeIcon type={current.type} />
              <span>{TASK_TYPE_LABELS[current.type]}</span>
              <span className="font-mono font-medium text-foreground">{current.identifier}</span>
              {current.parent && (
                <>
                  <span>en</span>
                  <Link
                    to="/projects/$projectId/tasks/$taskNumber"
                    params={{ projectId, taskNumber: String(current.parent.number) }}
                    className="font-medium text-foreground hover:underline"
                  >
                    {current.parent.identifier} · {current.parent.title}
                  </Link>
                </>
              )}
            </span>
            {current.description ? (
              <span className="whitespace-pre-line">{current.description}</span>
            ) : (
              "Sin descripción"
            )}
          </span>
        }
        actions={
          <div className="flex items-center gap-2">
            {(editable || can("tasks:delete")) && (
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={<Button variant="ghost" size="icon" aria-label="Más acciones" />}
                >
                  <DotsThreeIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-fit">
                  {editable && (
                    <DropdownMenuGroup>
                      <DropdownMenuItem onClick={() => setEditing(true)}>
                        <PencilSimpleIcon />
                        Editar
                      </DropdownMenuItem>
                    </DropdownMenuGroup>
                  )}
                  {can("tasks:delete") && (
                    <>
                      {editable && <DropdownMenuSeparator />}
                      <DropdownMenuGroup>
                        <DropdownMenuItem
                          variant="destructive"
                          onClick={() => setConfirmDelete(true)}
                        >
                          <TrashIcon />
                          Eliminar
                        </DropdownMenuItem>
                      </DropdownMenuGroup>
                    </>
                  )}
                </DropdownMenuContent>
              </DropdownMenu>
            )}
          </div>
        }
      />

      <div className="flex flex-col gap-2">
        <TaskSummary projectId={projectId} task={current} />
      </div>

      {current.bug && (
        <div className="max-w-4xl [font-size:inherit] [line-height:inherit]">
          <BugDetailsSection bug={current.bug} />
        </div>
      )}

      <Tabs value={activeTab} onValueChange={(value) => setTab(value)} className="gap-4">
        <TabsList variant="line" className="w-full justify-start">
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
          {current.bug && (
            <TabsTrigger value="proposals" className="flex-none">
              <SparkleIcon className="text-ai" />
              Sugerencias
              <TabCount value={proposals.data?.length} />
            </TabsTrigger>
          )}
          <TabsTrigger value="related" className="flex-none">
            <GraphIcon className="text-ai" />
            Relacionados
            <TabCount value={relatedCount} />
          </TabsTrigger>
          <TabsTrigger value="mentions" className="flex-none">
            <AtIcon className="text-ai" />
            Menciones
            <TabCount value={mentions.data?.length} />
          </TabsTrigger>
        </TabsList>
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
        {current.bug && (
          <TabsContent
            value="proposals"
            className="max-w-4xl [font-size:inherit] [line-height:inherit]"
          >
            <BugResolutionPanel projectId={projectId} task={current} canRequest={editable} />
          </TabsContent>
        )}
        <TabsContent value="related" className="[font-size:inherit] [line-height:inherit]">
          <RelatedPanel projectId={projectId} task={current} />
        </TabsContent>
        <TabsContent value="mentions" className="[font-size:inherit] [line-height:inherit]">
          <MentionsPanel projectId={projectId} task={current} />
        </TabsContent>
      </Tabs>

      <TaskFormSheet projectId={projectId} open={editing} onOpenChange={setEditing} task={current} />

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
