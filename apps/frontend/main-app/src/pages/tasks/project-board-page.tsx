import { useState, type DragEvent, type ReactNode } from "react"
import { Link, useSearch } from "@tanstack/react-router"
import { keepPreviousData, useQueries } from "@tanstack/react-query"
import { DotsThreeIcon, PlusIcon, ProhibitIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { tasksKeys } from "@/hooks/queries/tasks/tasks.keys"
import { useUpdateTask } from "@/hooks/queries/tasks/use-task-mutations"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { getErrorMessage } from "@/lib/http/error-message"
import { toTaskFilters, type TaskSearch } from "@/lib/task-search"
import { cn } from "@/lib/utils"
import { tasksService } from "@/services/tasks/tasks.service"
import type { BugDetails, Task, TasksRequest } from "@/services/tasks/tasks.types"
import { allowedTargets } from "@/services/workflows/workflows.mappers"
import type { Workflow, WorkflowStatus } from "@/services/workflows/workflows.types"
import { useCurrentProject, useProjectPermissions } from "../projects/project-context"
import {
  BugSeverityBadge,
  TaskAssigneeAvatar,
  TaskCommentCount,
  TaskPriorityIcon,
  TaskProgress,
  TaskStatusIcon,
  TaskTypeIcon,
} from "./task-badges"
import { closesBug } from "./bug-closing"
import { BugResolutionDialog } from "./bug-resolution"
import { TaskFiltersBar } from "./task-filters-bar"
import { TaskFormSheet, type TaskDefaults } from "./task-form-sheet"
import { TaskDueDate } from "./task-row"

/** Cards fetched per column: a larger column is narrowed down with the filters. */
const COLUMN_SIZE = 100

/** MIME type of a dragged card: only our cards can be dropped on the columns. */
const DRAG_TYPE = "application/x-athena-task"

/** The card being dragged: which columns accept it depends on its status. */
type Dragging = { number: number; statusId: string } | null

interface CardProps {
  projectId: string
  task: Task
  /** Shown status: the new one while a move is being saved. */
  statusId: string
  workflow: Workflow
  editable: boolean
  /** Its status change is being saved. */
  moving: boolean
  onMove: (task: Task, statusId: string) => void
  onDragStart: (task: Task) => void
  onDragEnd: () => void
}

function TaskCard({
  projectId,
  task,
  statusId,
  workflow,
  editable,
  moving,
  onMove,
  onDragStart,
  onDragEnd,
}: CardProps) {
  const [dragging, setDragging] = useState(false)
  const targets = allowedTargets(workflow, statusId)
  const reachable = workflow.statuses.filter((status) => targets.has(status.id))

  const handleDragStart = (event: DragEvent) => {
    event.dataTransfer.setData(DRAG_TYPE, String(task.number))
    event.dataTransfer.effectAllowed = "move"
    setDragging(true)
    onDragStart(task)
  }

  return (
    <li
      draggable={editable}
      onDragStart={editable ? handleDragStart : undefined}
      onDragEnd={() => {
        setDragging(false)
        onDragEnd()
      }}
      className={cn(
        "group/card flex min-w-0 flex-col gap-2 rounded-2xl border bg-card p-3 text-card-foreground shadow-xs transition-opacity",
        editable && "cursor-grab active:cursor-grabbing",
        (dragging || moving) && "opacity-50",
      )}
    >
      <div className="flex items-start gap-2">
        <Link
          to="/projects/$projectId/tasks/$taskNumber"
          params={{ projectId, taskNumber: String(task.number) }}
          className="min-w-0 flex-1 text-xs leading-snug hover:underline"
          draggable={false}
        >
          {task.title}
        </Link>
        {editable && (
          <DropdownMenu>
            <DropdownMenuTrigger
              render={
                <Button
                  variant="ghost"
                  size="icon-xs"
                  className="-mt-0.5 -mr-1"
                  aria-label={`Mover ${task.identifier}`}
                />
              }
            >
              <DotsThreeIcon />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-fit min-w-44">
              <DropdownMenuGroup>
                <DropdownMenuLabel>Mover a</DropdownMenuLabel>
                {reachable.length === 0 ? (
                  <DropdownMenuItem disabled>
                    <ProhibitIcon />
                    El flujo no permite moverla
                  </DropdownMenuItem>
                ) : (
                  reachable.map((status) => (
                    <DropdownMenuItem key={status.id} onClick={() => onMove(task, status.id)}>
                      <TaskStatusIcon category={status.category} />
                      {status.name}
                    </DropdownMenuItem>
                  ))
                )}
              </DropdownMenuGroup>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
      {task.parent && (
        <span className="flex min-w-0 items-center gap-1 text-xs text-muted-foreground">
          <TaskTypeIcon type="epic" className="size-3" />
          <span className="truncate">{task.parent.title}</span>
        </span>
      )}
      {/* The fields wrap onto a second line instead of overflowing the card */}
      <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1.5">
        <TaskTypeIcon type={task.type} className="size-3.5" />
        <span className="font-mono text-xs text-muted-foreground">{task.identifier}</span>
        <TaskPriorityIcon priority={task.priority} />
        {task.bug && <BugSeverityBadge severity={task.bug.severity} />}
        <TaskProgress done={task.doneChildCount} total={task.childCount} className="[&>div]:w-8" />
        <TaskCommentCount count={task.commentCount} />
        <span className="ml-auto flex shrink-0 items-center gap-2">
          <TaskDueDate task={task} />
          <TaskAssigneeAvatar assignee={task.assignee} />
        </span>
      </div>
    </li>
  )
}

interface ColumnProps {
  status: WorkflowStatus
  tasks: Task[] | undefined
  /** Cards of this status not fetched (beyond COLUMN_SIZE). */
  hidden: number
  isPending: boolean
  editable: boolean
  /**
   * While a card is dragged: whether it can be dropped here (a transition exists),
   * `undefined` when nothing is dragged.
   */
  dropAllowed: boolean | undefined
  onDropTask: (number: number, statusId: string) => void
  onAdd: (statusId: string) => void
  renderCard: (task: Task) => ReactNode
}

function BoardColumn({
  status,
  tasks,
  hidden,
  isPending,
  editable,
  dropAllowed,
  onDropTask,
  onAdd,
  renderCard,
}: ColumnProps) {
  const [over, setOver] = useState(false)

  const accepts = (event: DragEvent) =>
    editable && dropAllowed === true && event.dataTransfer.types.includes(DRAG_TYPE)

  return (
    <section
      aria-label={status.name}
      onDragOver={(event) => {
        if (!accepts(event)) return
        event.preventDefault()
        event.dataTransfer.dropEffect = "move"
        setOver(true)
      }}
      onDragLeave={(event) => {
        // Leaving to a child (a card) is still inside the column
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOver(false)
      }}
      onDrop={(event) => {
        setOver(false)
        if (!accepts(event)) return
        event.preventDefault()
        const number = Number(event.dataTransfer.getData(DRAG_TYPE))
        if (number) onDropTask(number, status.id)
      }}
      className={cn(
        "flex w-72 shrink-0 flex-col gap-2 rounded-xl bg-muted/50 p-2 transition-[background-color,opacity] lg:w-auto lg:min-w-56 lg:flex-1",
        // While dragging, columns the workflow does not allow fade out
        dropAllowed === false && "opacity-40",
        over && "bg-primary/10 ring-2 ring-primary/40",
      )}
    >
      <header className="flex items-center gap-2 px-1 py-1">
        <TaskStatusIcon category={status.category} />
        <h2 className="truncate text-xs font-medium">{status.name}</h2>
        <span className="text-xs text-muted-foreground tabular-nums">
          {tasks ? tasks.length + hidden : ""}
        </span>
        {editable && (
          <Button
            variant="ghost"
            size="icon-xs"
            className="ml-auto"
            aria-label={`Nueva tarea en ${status.name}`}
            onClick={() => onAdd(status.id)}
          >
            <PlusIcon />
          </Button>
        )}
      </header>
      {isPending ? (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-20 rounded-2xl" />
          <Skeleton className="h-20 rounded-2xl" />
        </div>
      ) : (
        <ul className="flex min-h-24 flex-col gap-2">
          {tasks?.map(renderCard)}
          {tasks?.length === 0 && (
            <li className="rounded-2xl border border-dashed px-3 py-6 text-center text-xs text-muted-foreground">
              {editable ? "Arrastra tareas aquí" : "Sin tareas"}
            </li>
          )}
        </ul>
      )}
      {hidden > 0 && (
        <p className="px-1 text-xs text-muted-foreground">
          Y {hidden} más. Usa los filtros para verlas.
        </p>
      )}
    </section>
  )
}

/** One query per column (status of the workflow): each shows its own first COLUMN_SIZE cards. */
function useBoardColumns(projectId: string, statuses: WorkflowStatus[], search: TaskSearch) {
  const organizationId = useActiveOrganizationId()
  const { data: user } = useCurrentUser()
  const filters = toTaskFilters({ ...search, status: undefined }, user.id)

  return useQueries({
    queries: statuses.map((status) => {
      const request: TasksRequest = {
        page: 1,
        pageSize: COLUMN_SIZE,
        ...filters,
        types: ["task", "bug"],
        statusIds: [status.id],
      }
      return {
        queryKey: tasksKeys.list(organizationId, projectId, request),
        queryFn: ({ signal }: { signal: AbortSignal }) =>
          tasksService.getTasks(projectId, request, signal),
        enabled: !!organizationId,
        placeholderData: keepPreviousData,
      }
    }),
  })
}

/**
 * Board of the current project: its tasks and bugs in one column per status of the
 * workflow. Moving a card (drag and drop, or its menu) changes its status; only the
 * moves allowed by the workflow's transitions are offered. Subtasks are managed
 * inside their task.
 */
export function ProjectBoardPage() {
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const editable = can("tasks:write")
  const search: TaskSearch = useSearch({ strict: false })
  const workflow = useWorkflow(project.id)
  const loadedWorkflow = workflow.data
  const statuses = loadedWorkflow?.statuses ?? []
  const columns = useBoardColumns(project.id, statuses, search)
  const updateTask = useUpdateTask(project.id)

  // Moves being saved: the card is shown in its new column right away (optimistic)
  const [moves, setMoves] = useState<ReadonlyMap<number, string>>(new Map())
  const [dragging, setDragging] = useState<Dragging>(null)
  // Defaults live in state: the form panel resets its form when they change
  const [creating, setCreating] = useState<{ open: boolean; defaults?: TaskDefaults }>({
    open: false,
  })
  const create = (statusId?: string) =>
    setCreating({
      open: true,
      defaults: { type: "task", statusId, epicNumber: search.epic ?? null },
    })

  // Columns refetch independently: right after a move, the old column may still hold
  // a stale copy of the task the new column already has. Keep the latest one
  const latest = new Map<string, Task>()
  for (const task of columns.flatMap((column) => column.data?.items ?? [])) {
    const seen = latest.get(task.id)
    if (!seen || task.updatedAt > seen.updatedAt) latest.set(task.id, task)
  }
  const allTasks = [...latest.values()]
  const statusOf = (task: Task) => moves.get(task.number) ?? task.status.id
  const dragTargets = dragging && allowedTargets(loadedWorkflow, dragging.statusId)

  // A bug dropped on a finished column: ask how it was resolved first
  const [closing, setClosing] = useState<{ task: Task; statusId: string } | null>(null)

  const move = (task: Task, statusId: string, bug?: Partial<BugDetails> | null) => {
    if (statusOf(task) === statusId) return
    if (bug === undefined && closesBug(task, statusId, loadedWorkflow)) {
      setClosing({ task, statusId })
      return
    }
    setMoves((current) => new Map(current).set(task.number, statusId))
    updateTask.mutate(
      { number: task.number, input: bug ? { statusId, bug } : { statusId } },
      {
        // After the columns are refetched (or on error, back to where it was)
        onSettled: () =>
          setMoves((current) => {
            const next = new Map(current)
            next.delete(task.number)
            return next
          }),
      },
    )
  }

  const onDropTask = (number: number, statusId: string) => {
    const task = allTasks.find((candidate) => candidate.number === number)
    if (task) move(task, statusId)
  }

  const closingDialog = closing?.task.bug && (
    <BugResolutionDialog
      key={closing.task.id}
      bug={closing.task.bug}
      open
      saving={false}
      onCancel={() => setClosing(null)}
      onConfirm={(bug) => {
        setClosing(null)
        move(closing.task, closing.statusId, bug)
      }}
    />
  )

  const error = workflow.error ?? columns.find((column) => column.error)?.error

  return (
    <div className="flex min-h-0 flex-1 flex-col gap-3">
      <TaskFiltersBar projectId={project.id} showEpic>
        {editable && (
          <Button onClick={() => create()}>
            <PlusIcon data-icon="inline-start" />
            Nueva tarea
          </Button>
        )}
      </TaskFiltersBar>

      {error ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar el tablero</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(error)}
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                void workflow.refetch()
                columns.forEach((column) => void column.refetch())
              }}
            >
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : !loadedWorkflow ? (
        <div className="flex gap-3">
          {Array.from({ length: 4 }, (_, index) => (
            <Skeleton key={index} className="h-64 flex-1 rounded-xl" />
          ))}
        </div>
      ) : (
        <div className="-mx-4 flex flex-1 gap-3 overflow-x-auto px-4 pb-2">
          {loadedWorkflow.statuses.map((status, index) => {
            const query = columns[index]
            const fetched = query?.data?.items.length ?? 0
            return (
              <BoardColumn
                key={status.id}
                status={status}
                tasks={
                  query?.data &&
                  allTasks
                    .filter((task) => statusOf(task) === status.id)
                    .sort((a, b) => a.number - b.number)
                }
                hidden={query?.data ? query.data.total - fetched : 0}
                isPending={!query || query.isPending}
                editable={editable}
                dropAllowed={
                  dragTargets
                    ? status.id === dragging?.statusId || dragTargets.has(status.id)
                    : undefined
                }
                onDropTask={onDropTask}
                onAdd={create}
                renderCard={(task) => (
                  <TaskCard
                    key={task.id}
                    projectId={project.id}
                    task={task}
                    statusId={statusOf(task)}
                    workflow={loadedWorkflow}
                    editable={editable}
                    moving={moves.has(task.number)}
                    onMove={(task, statusId) => move(task, statusId)}
                    onDragStart={(dragged) =>
                      setDragging({ number: dragged.number, statusId: statusOf(dragged) })
                    }
                    onDragEnd={() => setDragging(null)}
                  />
                )}
              />
            )
          })}
        </div>
      )}

      <TaskFormSheet
        projectId={project.id}
        open={creating.open}
        onOpenChange={(open) => setCreating((current) => ({ ...current, open }))}
        defaults={creating.defaults}
      />
      {closingDialog}
    </div>
  )
}
