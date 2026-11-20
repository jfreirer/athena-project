import { Link } from "@tanstack/react-router"
import { CalendarBlankIcon } from "@phosphor-icons/react"

import { useUpdateTask } from "@/hooks/queries/tasks/use-task-mutations"
import { formatDay } from "@/lib/format"
import { cn } from "@/lib/utils"
import { isOverdue } from "@/services/tasks/tasks.mappers"
import type { Task } from "@/services/tasks/tasks.types"
import {
  BugSeverityBadge,
  TaskAssigneeAvatar,
  TaskPriorityIcon,
  TaskProgress,
  TaskStatusLabel,
  TaskTypeIcon,
} from "./task-badges"
import { TaskStatusSelect } from "./task-field-selects"

/** Due date, in red when overdue. */
export function TaskDueDate({ task, className }: { task: Task; className?: string }) {
  if (!task.dueDate) return null
  const overdue = isOverdue(task.dueDate, task.status.category)
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 text-xs whitespace-nowrap text-muted-foreground",
        overdue && "font-medium text-destructive",
        className,
      )}
      title={overdue ? "Vencida" : "Fecha límite"}
    >
      <CalendarBlankIcon className="size-3.5" aria-hidden />
      {formatDay(task.dueDate)}
    </span>
  )
}

interface TaskRowProps {
  projectId: string
  task: Task
  /** The status can be changed from the row (project member or admin). */
  editable: boolean
  /** Show the epic/parent of the task (in flat lists, not inside its group). */
  showParent?: boolean
  /** Name of its project, when the list mixes several of them. */
  projectName?: string
  /** Show the assignee at the end of the row (hide it where every task is the user's own). */
  showAssignee?: boolean
}

/**
 * A task in a list: type, identifier, title, severity (bugs), progress, due date, priority,
 * status (only the statuses its workflow allows from the current one) and assignee.
 */
export function TaskRow({
  projectId,
  task,
  editable,
  showParent = false,
  projectName,
  showAssignee = true,
}: TaskRowProps) {
  const updateTask = useUpdateTask(projectId)
  const params = { projectId, taskNumber: String(task.number) }

  return (
    <li className="group/task flex min-h-11 items-center gap-3 px-3 py-1.5 hover:bg-muted/40">
      <TaskTypeIcon type={task.type} />
      <span className="w-16 shrink-0 font-mono text-xs text-muted-foreground">
        {task.identifier}
      </span>
      <div className="flex min-w-0 flex-1 flex-col">
        <Link
          to="/projects/$projectId/tasks/$taskNumber"
          params={params}
          className={cn(
            "truncate text-xs hover:underline",
            task.status.category === "done" && "text-muted-foreground line-through decoration-muted-foreground/50",
          )}
        >
          {task.title}
        </Link>
        {(projectName || (showParent && task.parent)) && (
          <span className="truncate text-xs text-muted-foreground">
            {[projectName, showParent && task.parent && `${task.parent.identifier} · ${task.parent.title}`]
              .filter(Boolean)
              .join(" · ")}
          </span>
        )}
      </div>
      {task.bug && <BugSeverityBadge severity={task.bug.severity} className="hidden sm:inline-flex" />}
      <TaskProgress
        done={task.doneChildCount}
        total={task.childCount}
        className="hidden shrink-0 sm:flex"
      />
      <TaskDueDate task={task} className="hidden md:inline-flex" />
      <TaskPriorityIcon priority={task.priority} />
      <div className="w-32 shrink-0">
        {editable ? (
          <TaskStatusSelect
            projectId={projectId}
            size="sm"
            variant="pill"
            current={task.status}
            value={task.status.id}
            onChange={(statusId) =>
              updateTask.mutate({ number: task.number, input: { statusId } })
            }
            disabled={updateTask.isPending}
            aria-label={`Estado de ${task.identifier}: ${task.status.name}`}
            className="w-full"
          />
        ) : (
          <span className="text-xs">
            <TaskStatusLabel status={task.status} />
          </span>
        )}
      </div>
      {showAssignee && <TaskAssigneeAvatar assignee={task.assignee} />}
    </li>
  )
}
