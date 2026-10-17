import { useState } from "react"
import { Link } from "@tanstack/react-router"
import {
  ClockIcon,
  DotsThreeIcon,
  PencilSimpleIcon,
  PlusIcon,
  TrashIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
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
import { Skeleton } from "@/components/ui/skeleton"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { toast } from "@/components/ui/toast"
import { useCurrentUser } from "@/hooks/queries/auth/use-current-user"
import { useDeleteTimeEntry, useTaskTime } from "@/hooks/queries/time/use-time"
import { formatDuration } from "@/lib/duration"
import { formatDay } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import { cn } from "@/lib/utils"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import type { Task } from "@/services/tasks/tasks.types"
import type { TimeEntry } from "@/services/time/time.types"
import { TaskAssigneeAvatar, TaskTypeIcon } from "./task-badges"
import { TimeEntrySheet } from "./time-entry-sheet"

/**
 * Logged time against the estimate: "5h 30m de 8h" and a bar that turns red past the
 * estimate. Without estimate, only the logged time.
 */
export function TimeProgress({
  logged,
  estimate,
  className,
}: {
  logged: number
  estimate: number | null
  className?: string
}) {
  const over = estimate !== null && logged > estimate
  return (
    <div className={cn("flex min-w-0 flex-col gap-1.5", className)}>
      <span className="text-sm tabular-nums">
        <span className={cn("font-medium", over && "text-destructive")}>{formatDuration(logged)}</span>
        {estimate !== null && (
          <span className="text-muted-foreground"> de {formatDuration(estimate)}</span>
        )}
      </span>
      {estimate !== null && (
        <div
          className="h-1.5 w-full max-w-48 overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={estimate}
          aria-valuenow={logged}
          aria-label={`${formatDuration(logged)} de ${formatDuration(estimate)} estimadas`}
        >
          <div
            className={cn("h-full rounded-full", over ? "bg-destructive" : "bg-primary")}
            style={{ width: `${Math.min(100, (logged / estimate) * 100)}%` }}
          />
        </div>
      )}
    </div>
  )
}

interface TaskTimeTabProps {
  projectId: string
  task: Task
  /** Can log time (project member or admin). */
  editable: boolean
  /** Can change anyone's entries (project admin). */
  canManageAll: boolean
}

/** Time logged on a task and below it, with its total; contributors log and edit theirs. */
export function TaskTimeTab({ projectId, task, editable, canManageAll }: TaskTimeTabProps) {
  const time = useTaskTime(projectId, task.number)
  const deleteEntry = useDeleteTimeEntry(projectId)
  const { data: user } = useCurrentUser()
  const [logging, setLogging] = useState(false)
  // The entry outlives `open` so the panel and the dialog keep their content while closing
  const [editing, setEditing] = useState<{ entry?: TimeEntry; open: boolean }>({ open: false })
  const [deleting, setDeleting] = useState<{ entry?: TimeEntry; open: boolean }>({ open: false })

  const isEpic = task.type === "epic"
  const canLog = editable && !isEpic
  const canChange = (entry: TimeEntry) => editable && (canManageAll || entry.user.id === user.id)
  // Entries logged below this item (subtasks, or an epic's tasks): show where
  const showTask = !!time.data?.entries.some((entry) => entry.task.id !== task.id)

  const onDelete = () => {
    const entry = deleting.entry
    if (!entry) return
    deleteEntry.mutate(entry.id, {
      onSuccess: () => toast.add({ type: "success", title: "Registro eliminado" }),
      onSettled: () => setDeleting((current) => ({ ...current, open: false })),
    })
  }

  return (
    <div className="flex max-w-4xl flex-col gap-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex flex-col gap-1">
          <span className="text-xs text-muted-foreground">
            {isEpic ? "Registrado en sus tareas y bugs" : "Registrado"}
          </span>
          <TimeProgress logged={task.loggedMinutes} estimate={task.totalEstimateMinutes} />
        </div>
        {canLog && (
          <Button onClick={() => setLogging(true)}>
            <PlusIcon data-icon="inline-start" />
            Registrar horas
          </Button>
        )}
      </div>

      {time.isPending ? (
        <div className="flex flex-col gap-2 rounded-xl border p-4">
          <Skeleton className="h-5 w-full" />
          <Skeleton className="h-5 w-2/3" />
        </div>
      ) : time.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudieron cargar las horas</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(time.error)}
            <Button variant="outline" size="sm" onClick={() => void time.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : time.data.entries.length === 0 ? (
        <Empty className="border">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ClockIcon />
            </EmptyMedia>
            <EmptyTitle>Sin horas registradas</EmptyTitle>
            <EmptyDescription>
              {isEpic
                ? "Las horas se registran en las tareas y bugs de la épica."
                : canLog
                  ? "Registra el tiempo que dedicas para saber cuánto ha costado."
                  : "Todavía nadie ha registrado tiempo aquí."}
            </EmptyDescription>
          </EmptyHeader>
          {canLog && (
            <EmptyContent>
              <Button variant="outline" onClick={() => setLogging(true)}>
                <PlusIcon data-icon="inline-start" />
                Registrar horas
              </Button>
            </EmptyContent>
          )}
        </Empty>
      ) : (
        <div className="rounded-xl border">
          <Table>
            <TableHeader>
              <TableRow className="hover:bg-transparent">
                <TableHead className="w-28">Día</TableHead>
                <TableHead>Persona</TableHead>
                {showTask && <TableHead>Elemento</TableHead>}
                <TableHead className="w-24 text-right">Tiempo</TableHead>
                <TableHead className="hidden md:table-cell">Comentario</TableHead>
                <TableHead className="w-10">
                  <span className="sr-only">Acciones</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {time.data.entries.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="whitespace-nowrap">{formatDay(entry.workDate)}</TableCell>
                  <TableCell>
                    <span className="flex min-w-0 items-center gap-2">
                      <TaskAssigneeAvatar assignee={entry.user} className="size-5" />
                      <span className="truncate">{userDisplayName(entry.user)}</span>
                    </span>
                  </TableCell>
                  {showTask && (
                    <TableCell className="max-w-0 min-w-40">
                      <Link
                        to="/projects/$projectId/tasks/$taskNumber"
                        params={{ projectId, taskNumber: String(entry.task.number) }}
                        className="flex min-w-0 items-center gap-1.5 hover:underline"
                      >
                        <TaskTypeIcon type={entry.task.type} className="size-3.5" />
                        <span className="font-mono text-muted-foreground">{entry.task.identifier}</span>
                        <span className="truncate">{entry.task.title}</span>
                      </Link>
                    </TableCell>
                  )}
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatDuration(entry.minutes)}
                  </TableCell>
                  <TableCell className="hidden max-w-0 truncate text-muted-foreground md:table-cell">
                    {entry.comment ?? ""}
                  </TableCell>
                  <TableCell className="text-right">
                    {canChange(entry) && (
                      <DropdownMenu>
                        <DropdownMenuTrigger
                          render={
                            <Button variant="ghost" size="icon-xs" aria-label="Acciones del registro" />
                          }
                        >
                          <DotsThreeIcon />
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end" className="w-fit">
                          <DropdownMenuGroup>
                            <DropdownMenuItem onClick={() => setEditing({ entry, open: true })}>
                              <PencilSimpleIcon />
                              Editar
                            </DropdownMenuItem>
                            <DropdownMenuItem
                              variant="destructive"
                              onClick={() => setDeleting({ entry, open: true })}
                            >
                              <TrashIcon />
                              Eliminar
                            </DropdownMenuItem>
                          </DropdownMenuGroup>
                        </DropdownMenuContent>
                      </DropdownMenu>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <TimeEntrySheet projectId={projectId} open={logging} onOpenChange={setLogging} task={task} />
      <TimeEntrySheet
        projectId={projectId}
        open={editing.open}
        onOpenChange={(open) => setEditing((current) => ({ ...current, open }))}
        task={task}
        entry={editing.entry}
      />
      <ConfirmDialog
        open={deleting.open}
        onOpenChange={(open) => setDeleting((current) => ({ ...current, open }))}
        title="¿Eliminar este registro?"
        description={
          deleting.entry
            ? `${formatDuration(deleting.entry.minutes)} del ${formatDay(deleting.entry.workDate)}. Esta acción no se puede deshacer.`
            : ""
        }
        confirmLabel="Eliminar"
        onConfirm={onDelete}
        pending={deleteEntry.isPending}
      />
    </div>
  )
}
