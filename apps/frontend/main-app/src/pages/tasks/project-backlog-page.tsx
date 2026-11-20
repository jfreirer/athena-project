import { Fragment, useState, type ReactNode } from "react"
import { Link, useSearch } from "@tanstack/react-router"
import {
  CaretRightIcon,
  ListBulletsIcon,
  PlusIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { ListPagination } from "@/components/list-pagination"
import { SortableTableHead } from "@/components/sortable-table-head"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useUpdateTask } from "@/hooks/queries/tasks/use-task-mutations"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import {
  useClampPage,
  useListSearch,
  useListSorting,
  type ListSorting,
} from "@/hooks/use-list-search"
import { formatDuration } from "@/lib/duration"
import { getErrorMessage } from "@/lib/http/error-message"
import { hasTaskFilters, toTaskFilters, type TaskSearch } from "@/lib/task-search"
import { cn } from "@/lib/utils"
import { TASK_TYPE_LABELS, userDisplayName } from "@/services/tasks/tasks.mappers"
import type { Page } from "@/lib/http/pagination"
import type { Task, TaskSortField, TasksRequest } from "@/services/tasks/tasks.types"
import { useCurrentProject, useProjectPermissions } from "../projects/project-context"
import {
  BugSeverityBadge,
  TaskAssigneeAvatar,
  TaskCommentCount,
  TaskPriorityLabel,
  TaskProgress,
  TaskStatusLabel,
  TaskTypeIcon,
} from "./task-badges"
import { closesBug } from "./bug-closing"
import { BugResolutionDialog } from "./bug-resolution"
import { TaskStatusSelect } from "./task-field-selects"
import { TaskFiltersBar } from "./task-filters-bar"
import { TaskFormSheet, type TaskDefaults } from "./task-form-sheet"
import { TaskDueDate } from "./task-row"
import { BACKLOG_COLUMNS, useBacklogColumns, type BacklogColumn } from "./backlog-columns"
import { BacklogColumnsMenu } from "./backlog-columns-menu"
import { NewTaskMenu } from "./new-task-menu"

/** Tasks and bugs fetched per expanded epic (the top level is paginated). */
const GROUP_SIZE = 100
/** Columns always shown: key, title and actions. */
const FIXED_COLUMNS = 3

type Sorting = ListSorting<TaskSortField>

interface RowContext {
  projectId: string
  editable: boolean
  onAddTask: (defaults: TaskDefaults) => void
  /** Optional columns shown (see the "Columnas" menu). */
  columns: ReadonlySet<BacklogColumn>
}

/**
 * When each optional column of the backlog appears, by how much room the page has (its own
 * width, not the window's: the assistant panel takes space too). From the first to hide to
 * the last: progress, type, due date, priority, and the assignee's name. Key, title and
 * status are always there.
 */
const COLUMN_VISIBLE = {
  progress: "hidden @min-[1040px]/main:table-cell",
  type: "hidden @5xl/main:table-cell",
  dueDate: "hidden @4xl/main:table-cell",
  priority: "hidden @2xl/main:table-cell",
  assignee: "hidden @lg/main:table-cell",
  hours: "hidden @4xl/main:table-cell",
}

function LoadError({ error, onRetry, what }: { error: unknown; onRetry: () => void; what: string }) {
  return (
    <Alert variant="destructive">
      <WarningCircleIcon />
      <AlertTitle>No se pudieron cargar {what}</AlertTitle>
      <AlertDescription className="flex flex-col items-start gap-2">
        {getErrorMessage(error)}
        <Button variant="outline" size="sm" onClick={onRetry}>
          Reintentar
        </Button>
      </AlertDescription>
    </Alert>
  )
}

/** A row spanning the whole table (loading, empty or truncated notes). */
function NoteRow({
  depth = 0,
  span,
  children,
}: {
  depth?: number
  /** Number of columns of the table. */
  span: number
  children: ReactNode
}) {
  return (
    <TableRow className="hover:bg-transparent">
      <TableCell colSpan={span} className={cn("py-2.5 text-muted-foreground", depth && "pl-12")}>
        {children}
      </TableCell>
    </TableRow>
  )
}

function SkeletonRows({ rows, span, depth = 0 }: { rows: number; span: number; depth?: number }) {
  return Array.from({ length: rows }, (_, index) => (
    <TableRow key={index} className="hover:bg-transparent">
      <TableCell className={cn(depth && "pl-12")}>
        <Skeleton className="h-4 w-16" />
      </TableCell>
      <TableCell colSpan={span - 1}>
        <Skeleton className="h-4 w-2/3" />
      </TableCell>
    </TableRow>
  ))
}

function TruncatedNote({
  shown,
  total,
  span,
  depth,
}: {
  shown: number
  total: number
  span: number
  depth?: number
}) {
  if (total <= shown) return null
  return (
    <NoteRow depth={depth} span={span}>
      Mostrando {shown} de {total}. Usa la búsqueda o los filtros para encontrar el resto.
    </NoteRow>
  )
}

interface TaskTableRowProps extends RowContext {
  task: Task
  /** 0: top level. 1: inside an expanded epic. */
  depth?: number
  /** Only for epics in the tree: expand/collapse its tasks. */
  expanded?: boolean
  onToggle?: () => void
  /** Show the epic/parent under the title (flat results). */
  showParent?: boolean
}

/** A task, bug, epic or subtask as a row of the backlog table. */
function TaskTableRow({
  projectId,
  editable,
  onAddTask,
  columns,
  task,
  depth = 0,
  expanded,
  onToggle,
  showParent,
}: TaskTableRowProps) {
  const updateTask = useUpdateTask(projectId)
  const workflow = useWorkflow(projectId)
  // A bug moved to a finished status: ask how it was resolved first
  const [closingTo, setClosingTo] = useState<string | null>(null)
  const changeStatus = (statusId: string) =>
    closesBug(task, statusId, workflow.data)
      ? setClosingTo(statusId)
      : updateTask.mutate({ number: task.number, input: { statusId } })
  const isEpic = task.type === "epic"
  const done = task.status.category === "done"

  return (
    <TableRow className={cn(isEpic && !showParent && "bg-muted/30")}>
      <TableCell className={cn("w-28", depth && "pl-8")}>
        <div className="flex items-center gap-1.5">
          {onToggle ? (
            <Button
              variant="ghost"
              size="icon-xs"
              onClick={onToggle}
              aria-expanded={expanded}
              aria-label={`${expanded ? "Contraer" : "Expandir"} ${task.identifier}`}
            >
              <CaretRightIcon className={cn("transition-transform", expanded && "rotate-90")} />
            </Button>
          ) : (
            !showParent && <span className="w-5 shrink-0" aria-hidden />
          )}
          <span className="font-mono text-muted-foreground">{task.identifier}</span>
        </div>
      </TableCell>
      {columns.has("type") && (
        <TableCell className={cn("w-24", COLUMN_VISIBLE.type)}>
          <span className="inline-flex items-center gap-1.5">
            <TaskTypeIcon type={task.type} className="size-3.5" />
            {TASK_TYPE_LABELS[task.type]}
          </span>
        </TableCell>
      )}
      <TableCell className="max-w-0 min-w-40">
        <div className="flex min-w-0 items-center gap-2">
          <div className="flex min-w-0 flex-col">
            <Link
              to="/projects/$projectId/tasks/$taskNumber"
              params={{ projectId, taskNumber: String(task.number) }}
              className={cn(
                "truncate hover:underline",
                isEpic && "font-medium",
                done && "text-muted-foreground line-through decoration-muted-foreground/50",
              )}
            >
              {task.title}
            </Link>
            {showParent && task.parent && (
              <span className="truncate text-muted-foreground">
                {task.parent.identifier} · {task.parent.title}
              </span>
            )}
          </div>
          {task.bug && <BugSeverityBadge severity={task.bug.severity} />}
          <TaskCommentCount count={task.commentCount} />
        </div>
      </TableCell>
      {columns.has("progress") && (
        <TableCell className={cn("w-28", COLUMN_VISIBLE.progress)}>
          <TaskProgress done={task.doneChildCount} total={task.childCount} className="[&>div]:w-10" />
        </TableCell>
      )}
      {columns.has("status") && (
        <TableCell className="w-36">
          {editable ? (
            <TaskStatusSelect
              projectId={projectId}
              size="sm"
              variant="pill"
              current={task.status}
              value={task.status.id}
              onChange={changeStatus}
              disabled={updateTask.isPending}
              aria-label={`Estado de ${task.identifier}: ${task.status.name}`}
              className="w-full"
            />
          ) : (
            <TaskStatusLabel status={task.status} />
          )}
          {task.bug && closingTo && (
            <BugResolutionDialog
              bug={task.bug}
              open
              saving={updateTask.isPending}
              onCancel={() => setClosingTo(null)}
              onConfirm={(bug) =>
                updateTask.mutate(
                  {
                    number: task.number,
                    input: bug ? { statusId: closingTo, bug } : { statusId: closingTo },
                  },
                  { onSuccess: () => setClosingTo(null) },
                )
              }
            />
          )}
        </TableCell>
      )}
      {columns.has("priority") && (
        <TableCell className={cn("w-24", COLUMN_VISIBLE.priority)}>
          <TaskPriorityLabel priority={task.priority} />
        </TableCell>
      )}
      {columns.has("assignee") && (
        <TableCell className={cn("w-12 @3xl/main:w-40", COLUMN_VISIBLE.assignee)}>
          <span className="flex min-w-0 items-center gap-2">
            <TaskAssigneeAvatar assignee={task.assignee} className="size-5" />
            <span
              className={cn(
                "hidden truncate @3xl/main:inline",
                !task.assignee && "text-muted-foreground",
              )}
            >
              {task.assignee ? userDisplayName(task.assignee) : "Sin asignar"}
            </span>
          </span>
        </TableCell>
      )}
      {columns.has("due_date") && (
        <TableCell className={cn("w-28", COLUMN_VISIBLE.dueDate)}>
          <TaskDueDate task={task} />
        </TableCell>
      )}
      {columns.has("estimate") && (
        <TableCell className={cn("w-24 text-right tabular-nums", COLUMN_VISIBLE.hours)}>
          {task.totalEstimateMinutes !== null ? (
            <span className={cn(task.type === "epic" && "text-muted-foreground")}>
              {formatDuration(task.totalEstimateMinutes)}
            </span>
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </TableCell>
      )}
      {columns.has("logged") && (
        <TableCell className={cn("w-24 text-right tabular-nums", COLUMN_VISIBLE.hours)}>
          {task.loggedMinutes > 0 ? (
            <span
              className={cn(
                task.totalEstimateMinutes !== null &&
                  task.loggedMinutes > task.totalEstimateMinutes &&
                  "font-medium text-destructive",
              )}
            >
              {formatDuration(task.loggedMinutes)}
            </span>
          ) : (
            <span className="text-muted-foreground">—</span>
          )}
        </TableCell>
      )}
      <TableCell className="w-10 text-right">
        {isEpic && editable && (
          <Button
            variant="ghost"
            size="icon-xs"
            aria-label={`Nueva tarea en ${task.identifier}`}
            title="Nueva tarea en esta épica"
            onClick={() => onAddTask({ type: "task", epicNumber: task.number })}
          >
            <PlusIcon />
          </Button>
        )}
      </TableCell>
    </TableRow>
  )
}

/** The rows of the tasks and bugs of an epic, fetched when it is expanded. */
function EpicChildren({ epic, sort, ...context }: RowContext & { epic: Task; sort: Partial<TasksRequest> }) {
  const children = useTasks(context.projectId, {
    page: 1,
    pageSize: GROUP_SIZE,
    types: ["task", "bug"],
    parentNumber: epic.number,
    ...sort,
  })

  const span = columnCount(context.columns)
  if (children.isPending) {
    return <SkeletonRows rows={Math.min(epic.childCount, 3) || 1} span={span} depth={1} />
  }
  if (children.isError) {
    return (
      <NoteRow depth={1} span={span}>
        {getErrorMessage(children.error)}
      </NoteRow>
    )
  }
  if (children.data.total === 0) {
    return (
      <NoteRow depth={1} span={span}>
        Esta épica todavía no tiene tareas ni bugs.
      </NoteRow>
    )
  }
  return (
    <>
      {children.data.items.map((task) => (
        <TaskTableRow key={task.id} task={task} depth={1} {...context} />
      ))}
      <TruncatedNote
        shown={children.data.items.length}
        total={children.data.total}
        span={span}
        depth={1}
      />
    </>
  )
}

/** Number of columns of the table with the optional ones shown. */
const columnCount = (columns: ReadonlySet<BacklogColumn>) => FIXED_COLUMNS + columns.size

/** Header of the backlog table; every column but progress can sort it. */
function BacklogTableHeader({
  sorting,
  columns,
}: {
  sorting: Sorting
  columns: ReadonlySet<BacklogColumn>
}) {
  return (
    <TableHeader>
      <TableRow className="hover:bg-transparent">
        <SortableTableHead field="number" sorting={sorting} className="w-28">
          Clave
        </SortableTableHead>
        {columns.has("type") && (
          <SortableTableHead field="type" sorting={sorting} className={cn("w-24", COLUMN_VISIBLE.type)}>
            Tipo
          </SortableTableHead>
        )}
        <SortableTableHead field="title" sorting={sorting}>
          Título
        </SortableTableHead>
        {columns.has("progress") && (
          <TableHead className={cn("w-28 text-muted-foreground", COLUMN_VISIBLE.progress)}>
            Progreso
          </TableHead>
        )}
        {columns.has("status") && (
          <SortableTableHead field="status" sorting={sorting} className="w-36">
            Estado
          </SortableTableHead>
        )}
        {columns.has("priority") && (
          <SortableTableHead
            field="priority"
            sorting={sorting}
            firstOrder="desc"
            className={cn("w-24", COLUMN_VISIBLE.priority)}
          >
            Prioridad
          </SortableTableHead>
        )}
        {columns.has("assignee") && (
          <SortableTableHead
            field="assignee"
            sorting={sorting}
            className={cn("w-12 @3xl/main:w-40", COLUMN_VISIBLE.assignee)}
          >
            <span className="@3xl/main:hidden">Resp.</span>
            <span className="hidden @3xl/main:inline">Responsable</span>
          </SortableTableHead>
        )}
        {columns.has("due_date") && (
          <SortableTableHead
            field="due_date"
            sorting={sorting}
            className={cn("w-28", COLUMN_VISIBLE.dueDate)}
          >
            Fecha límite
          </SortableTableHead>
        )}
        {columns.has("estimate") && (
          <SortableTableHead
            field="estimate"
            sorting={sorting}
            firstOrder="desc"
            align="right"
            className={cn("w-24", COLUMN_VISIBLE.hours)}
          >
            Estimado
          </SortableTableHead>
        )}
        {columns.has("logged") && (
          <SortableTableHead
            field="logged"
            sorting={sorting}
            firstOrder="desc"
            align="right"
            className={cn("w-24", COLUMN_VISIBLE.hours)}
          >
            Registrado
          </SortableTableHead>
        )}
        <TableHead className="w-10">
          <span className="sr-only">Acciones</span>
        </TableHead>
      </TableRow>
    </TableHeader>
  )
}

/** Range, page size and page links under the table (page and size live in the URL). */
function BacklogPagination({ data, label }: { data: Page<Task>; label: string }) {
  const { setPageSize } = useListSearch()
  return (
    <ListPagination
      label={label}
      page={data.page}
      pages={data.pages}
      pageSize={data.pageSize}
      total={data.total}
      count={data.items.length}
      onPageSizeChange={(nextPageSize) => void setPageSize(nextPageSize)}
    />
  )
}

function TableFrame({ busy, children }: { busy?: boolean; children: ReactNode }) {
  return (
    <div className={cn("transition-opacity", busy && "opacity-60")} aria-busy={busy}>
      <Table>{children}</Table>
    </div>
  )
}

/**
 * The backlog as a tree: epics and the tasks/bugs outside any epic, sorted together and
 * paginated; each epic expands to its tasks and bugs (sorted the same way).
 */
function BacklogTree({
  sorting,
  onEmpty,
  ...context
}: RowContext & { sorting: Sorting; onEmpty: ReactNode }) {
  const { page, pageSize, setPage } = useListSearch()
  const sort = { sort: sorting.field, order: sorting.order }
  const topLevel = useTasks(context.projectId, {
    page,
    pageSize,
    types: ["epic", "task", "bug"],
    withoutParent: true,
    ...sort,
  })
  useClampPage(page, topLevel.data?.pages, topLevel.isPlaceholderData, setPage)
  // Epics start expanded; the user collapses the ones it does not need
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(new Set())
  const toggle = (id: string) =>
    setCollapsed((current) => {
      const next = new Set(current)
      if (!next.delete(id)) next.add(id)
      return next
    })

  if (topLevel.isError) {
    return (
      <LoadError error={topLevel.error} onRetry={() => void topLevel.refetch()} what="el backlog" />
    )
  }
  if (topLevel.data?.total === 0) return onEmpty

  return (
    <div className="flex flex-col gap-3">
      <TableFrame busy={topLevel.isPlaceholderData}>
        <BacklogTableHeader sorting={sorting} columns={context.columns} />
        <TableBody>
          {topLevel.isPending ? (
            <SkeletonRows rows={5} span={columnCount(context.columns)} />
          ) : (
            topLevel.data.items.map((task) => {
              if (task.type !== "epic") return <TaskTableRow key={task.id} task={task} {...context} />
              const expanded = !collapsed.has(task.id)
              return (
                <Fragment key={task.id}>
                  <TaskTableRow
                    task={task}
                    expanded={expanded}
                    onToggle={() => toggle(task.id)}
                    {...context}
                  />
                  {expanded && <EpicChildren epic={task} sort={sort} {...context} />}
                </Fragment>
              )
            })
          )}
        </TableBody>
      </TableFrame>
      {topLevel.data && <BacklogPagination data={topLevel.data} label="Paginación del backlog" />}
    </div>
  )
}

/** With filters: a flat, paginated table of every matching item (epics, tasks, bugs and subtasks). */
function FilteredResults({
  search,
  sorting,
  ...context
}: RowContext & { search: TaskSearch; sorting: Sorting }) {
  const { data: user } = useCurrentUser()
  const { page, pageSize, setPage } = useListSearch()
  const results = useTasks(context.projectId, {
    page,
    pageSize,
    ...toTaskFilters(search, user.id),
    sort: sorting.field,
    order: sorting.order,
  })
  useClampPage(page, results.data?.pages, results.isPlaceholderData, setPage)

  if (results.isError) {
    return <LoadError error={results.error} onRetry={() => void results.refetch()} what="las tareas" />
  }
  if (results.data?.total === 0) {
    return (
      <Empty>
        <EmptyHeader>
          <EmptyTitle>Sin resultados</EmptyTitle>
          <EmptyDescription>Ninguna tarea coincide con los filtros.</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  }
  return (
    <div className="flex flex-col gap-3">
      <TableFrame busy={results.isPlaceholderData}>
        <BacklogTableHeader sorting={sorting} columns={context.columns} />
        <TableBody>
          {results.isPending ? (
            <SkeletonRows rows={5} span={columnCount(context.columns)} />
          ) : (
            results.data.items.map((task) => (
              <TaskTableRow key={task.id} task={task} showParent {...context} />
            ))
          )}
        </TableBody>
      </TableFrame>
      {results.data && <BacklogPagination data={results.data} label="Paginación de resultados" />}
    </div>
  )
}

/**
 * Backlog of the current project: one table, sortable by any column, with its epics
 * expandable to their tasks and bugs. With filters, a flat table of the matching items.
 */
export function ProjectBacklogPage() {
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  const editable = can("tasks:write")
  const search: TaskSearch = useSearch({ strict: false })
  const filtering = hasTaskFilters(search)
  const sorting = useListSorting<TaskSortField>("number")
  const { setSort } = useListSearch()
  const columns = useBacklogColumns()

  // Defaults live in state: the form panel resets its form when they change
  const [creating, setCreating] = useState<{ open: boolean; defaults?: TaskDefaults }>({
    open: false,
  })
  const create = (defaults: TaskDefaults) => setCreating({ open: true, defaults })
  const context: RowContext = {
    projectId: project.id,
    editable,
    onAddTask: create,
    columns: columns.visible,
  }
  // Hiding the column the table is sorted by goes back to the default order
  const onHideColumn = (id: BacklogColumn) => {
    const sort = BACKLOG_COLUMNS.find((column) => column.id === id)?.sort
    if (sort && sort === sorting.field) void setSort(undefined)
  }

  const empty = (
    <Empty>
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <ListBulletsIcon />
        </EmptyMedia>
        <EmptyTitle>El backlog está vacío</EmptyTitle>
        <EmptyDescription>
          {editable
            ? `Crea la primera tarea de ${project.name}. Las tareas se numeran ${project.key}-1, ${project.key}-2…`
            : "Todavía no hay tareas en este proyecto."}
        </EmptyDescription>
      </EmptyHeader>
      {editable && (
        <EmptyContent>
          <NewTaskMenu variant="outline" onSelect={(type) => create({ type })} />
        </EmptyContent>
      )}
    </Empty>
  )

  return (
    <div className="flex flex-col gap-3">
      <TaskFiltersBar projectId={project.id} showStatus>
        <BacklogColumnsMenu columns={columns} onHide={onHideColumn} />
        {editable && <NewTaskMenu onSelect={(type) => create({ type })} />}
      </TaskFiltersBar>

      {filtering ? (
        <FilteredResults search={search} sorting={sorting} {...context} />
      ) : (
        <BacklogTree sorting={sorting} onEmpty={empty} {...context} />
      )}

      <TaskFormSheet
        projectId={project.id}
        open={creating.open}
        onOpenChange={(open) => setCreating((current) => ({ ...current, open }))}
        defaults={creating.defaults}
      />
    </div>
  )
}
