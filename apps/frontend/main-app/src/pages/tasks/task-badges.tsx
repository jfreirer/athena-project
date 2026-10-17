import {
  BugIcon,
  CaretDoubleUpIcon,
  ChatCircleIcon,
  CaretDownIcon,
  CaretUpIcon,
  CheckCircleIcon,
  CheckSquareIcon,
  CircleDashedIcon,
  CircleHalfIcon,
  EqualsIcon,
  WarningOctagonIcon,
  LightningIcon,
  TreeStructureIcon,
  type Icon,
} from "@phosphor-icons/react"

import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { cn } from "@/lib/utils"
import {
  BUG_SEVERITY_LABELS,
  TASK_PRIORITY_LABELS,
  TASK_TYPE_LABELS,
  userDisplayName,
} from "@/services/tasks/tasks.mappers"
import type {
  BugSeverity,
  TaskPriority,
  TaskStatusRef,
  TaskType,
  TaskUser,
} from "@/services/tasks/tasks.types"
import type { StatusCategory } from "@/services/workflows/workflows.types"

const TYPE_ICONS: Record<TaskType, { icon: Icon; className: string }> = {
  epic: { icon: LightningIcon, className: "text-violet-600 dark:text-violet-400" },
  task: { icon: CheckSquareIcon, className: "text-sky-600 dark:text-sky-400" },
  bug: { icon: BugIcon, className: "text-red-600 dark:text-red-400" },
  subtask: { icon: TreeStructureIcon, className: "text-teal-600 dark:text-teal-400" },
}

export function TaskTypeIcon({ type, className }: { type: TaskType; className?: string }) {
  const { icon: TypeIcon, className: color } = TYPE_ICONS[type]
  return (
    <TypeIcon
      weight="fill"
      className={cn("size-4 shrink-0", color, className)}
      aria-label={TASK_TYPE_LABELS[type]}
      role="img"
    />
  )
}

/**
 * Statuses are per project: their look comes from their category. In-progress
 * statuses all share one icon; their name tells them apart.
 */
const CATEGORY_ICONS: Record<StatusCategory, { icon: Icon; className: string }> = {
  todo: { icon: CircleDashedIcon, className: "text-muted-foreground" },
  in_progress: { icon: CircleHalfIcon, className: "text-sky-600 dark:text-sky-400" },
  done: { icon: CheckCircleIcon, className: "text-emerald-600 dark:text-emerald-400" },
}

export function TaskStatusIcon({
  category,
  className,
}: {
  category: StatusCategory
  className?: string
}) {
  const { icon: StatusIcon, className: color } = CATEGORY_ICONS[category]
  return (
    <StatusIcon
      weight={category === "done" ? "fill" : "bold"}
      className={cn("size-3.5 shrink-0", color, className)}
      aria-hidden
    />
  )
}

/** Icon + name of a workflow status, e.g. in a table cell or a select item. */
export function TaskStatusLabel({ status }: { status: Pick<TaskStatusRef, "name" | "category"> }) {
  return (
    <span className="inline-flex min-w-0 items-center gap-1.5 whitespace-nowrap">
      <TaskStatusIcon category={status.category} />
      <span className="truncate">{status.name}</span>
    </span>
  )
}

const PRIORITY_ICONS: Record<TaskPriority, { icon: Icon; className: string }> = {
  urgent: { icon: CaretDoubleUpIcon, className: "text-red-600 dark:text-red-400" },
  high: { icon: CaretUpIcon, className: "text-orange-600 dark:text-orange-400" },
  medium: { icon: EqualsIcon, className: "text-amber-600 dark:text-amber-400" },
  low: { icon: CaretDownIcon, className: "text-sky-600 dark:text-sky-400" },
}

export function TaskPriorityIcon({
  priority,
  className,
}: {
  priority: TaskPriority
  className?: string
}) {
  const { icon: PriorityIcon, className: color } = PRIORITY_ICONS[priority]
  const label = `Prioridad ${TASK_PRIORITY_LABELS[priority].toLowerCase()}`
  return (
    <PriorityIcon
      weight="bold"
      className={cn("size-3.5 shrink-0", color, className)}
      aria-label={label}
      role="img"
    >
      <title>{label}</title>
    </PriorityIcon>
  )
}

export function TaskPriorityLabel({ priority }: { priority: TaskPriority }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <TaskPriorityIcon priority={priority} />
      {TASK_PRIORITY_LABELS[priority]}
    </span>
  )
}

const SEVERITY_STYLES: Record<BugSeverity, string> = {
  blocker: "bg-red-600 text-white dark:bg-red-500",
  critical: "bg-red-500/15 text-red-700 dark:text-red-300",
  major: "bg-orange-500/15 text-orange-700 dark:text-orange-300",
  minor: "bg-amber-500/15 text-amber-700 dark:text-amber-300",
  trivial: "bg-muted text-muted-foreground",
}

/** Severity of a bug, as a small colored pill. */
export function BugSeverityBadge({
  severity,
  className,
}: {
  severity: BugSeverity
  className?: string
}) {
  return (
    <span
      className={cn(
        "inline-flex h-5 shrink-0 items-center gap-1 rounded-full px-2 text-[0.625rem] font-medium whitespace-nowrap",
        SEVERITY_STYLES[severity],
        className,
      )}
      title={`Severidad ${BUG_SEVERITY_LABELS[severity].toLowerCase()}`}
    >
      {(severity === "blocker" || severity === "critical") && (
        <WarningOctagonIcon weight="fill" className="size-3" aria-hidden />
      )}
      {BUG_SEVERITY_LABELS[severity]}
    </span>
  )
}

/** Done children out of the total, as a bar and a count ("2/5"). Nothing without children. */
export function TaskProgress({
  done,
  total,
  className,
}: {
  done: number
  total: number
  className?: string
}) {
  if (total === 0) return null
  const percent = Math.round((done / total) * 100)
  return (
    <div
      className={cn("flex items-center gap-2", className)}
      title={`${done} de ${total} hechas`}
    >
      <div
        className="h-1.5 w-16 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={done}
        aria-label={`${done} de ${total} hechas`}
      >
        <div
          className="h-full rounded-full bg-emerald-500 transition-[width]"
          style={{ width: `${percent}%` }}
        />
      </div>
      <span className="text-xs text-muted-foreground tabular-nums">
        {done}/{total}
      </span>
    </div>
  )
}

function initials(user: Pick<TaskUser, "fullName" | "email">) {
  const words = userDisplayName(user).split(/[\s@.]+/).filter(Boolean)
  return (words.length > 1 ? words[0][0] + words[1][0] : (words[0] ?? "?").slice(0, 2)).toUpperCase()
}

/** Initials of the assignee (or a dashed circle when unassigned), with the name as tooltip. */
export function TaskAssigneeAvatar({
  assignee,
  className,
}: {
  assignee: TaskUser | null
  className?: string
}) {
  if (!assignee) {
    return (
      <span
        className={cn(
          "inline-flex size-6 shrink-0 items-center justify-center rounded-full border border-dashed text-muted-foreground",
          className,
        )}
        title="Sin asignar"
        aria-label="Sin asignar"
        role="img"
      />
    )
  }
  const name = userDisplayName(assignee)
  return (
    <Avatar size="sm" className={className} title={name} aria-label={name} role="img">
      <AvatarFallback className="text-[0.625rem] font-medium">{initials(assignee)}</AvatarFallback>
    </Avatar>
  )
}

/** Number of comments of a work item (nothing without comments). */
export function TaskCommentCount({ count, className }: { count: number; className?: string }) {
  if (count === 0) return null
  return (
    <span
      className={cn("inline-flex shrink-0 items-center gap-0.5 text-xs text-muted-foreground tabular-nums", className)}
      title={`${count} ${count === 1 ? "comentario" : "comentarios"}`}
    >
      <ChatCircleIcon className="size-3.5" aria-hidden />
      {count}
      <span className="sr-only">{count === 1 ? "comentario" : "comentarios"}</span>
    </span>
  )
}
