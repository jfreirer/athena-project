import type { ReactNode } from "react"

import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import {
  BUG_RESOLUTION_LABELS,
  BUG_RESOLUTIONS,
  BUG_SEVERITIES,
  BUG_SEVERITY_LABELS,
  TASK_PRIORITIES,
  userDisplayName,
} from "@/services/tasks/tasks.mappers"
import type {
  BugResolution,
  BugSeverity,
  TaskPriority,
  TaskStatusRef,
} from "@/services/tasks/tasks.types"
import { allowedTargets } from "@/services/workflows/workflows.mappers"
import {
  BugSeverityBadge,
  TaskAssigneeAvatar,
  TaskPriorityLabel,
  TaskStatusLabel,
  TaskTypeIcon,
} from "./task-badges"

/** Value of the "nothing selected" option: Select values cannot be null. */
const NONE = "none"

/** Epics offered in the epic selector (an epic per project is a large body of work). */
const MAX_EPICS = 100

interface FieldSelectProps<T> {
  value: T
  onChange: (value: T) => void
  disabled?: boolean
  id?: string
  /** Accessible name when there is no visible <label>. */
  "aria-label"?: string
  className?: string
  size?: "sm" | "default"
  /** `pill` inside dense rows (tables, lists); the underline of forms by default. */
  variant?: "underline" | "pill"
}

function OptionsSelect<T extends string>({
  items,
  value,
  onChange,
  disabled,
  id,
  className,
  size,
  variant,
  "aria-label": ariaLabel,
}: FieldSelectProps<T> & { items: { value: T; label: ReactNode }[] }) {
  return (
    <Select
      items={items}
      value={value}
      onValueChange={(next) => next !== null && onChange(next)}
      disabled={disabled}
    >
      <SelectTrigger
        id={id}
        size={size}
        variant={variant}
        className={className ?? "w-full"}
        aria-label={ariaLabel}
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  )
}

/**
 * A status of the project's workflow (by id).
 *
 * ``current``: the task's saved status. Only it and the statuses reachable from it
 * through a transition are offered. Omit it when creating (any status).
 */
export function TaskStatusSelect({
  projectId,
  current,
  value,
  ...props
}: FieldSelectProps<string> & { projectId: string; current?: TaskStatusRef }) {
  const workflow = useWorkflow(projectId)
  const reachable = current && allowedTargets(workflow.data, current.id)
  const statuses = (workflow.data?.statuses ?? []).filter(
    (status) => !reachable || status.id === current.id || reachable.has(status.id),
  )
  const items = statuses.map((status) => ({
    value: status.id,
    label: <TaskStatusLabel status={status} />,
  }))
  // The saved status is shown even before the workflow loads
  const known = items.some((item) => item.value === value)
  const fallback =
    current && current.id === value
      ? { value, label: <TaskStatusLabel status={current} /> }
      : { value, label: "…" }
  return <OptionsSelect items={known ? items : [...items, fallback]} value={value} {...props} />
}

const SEVERITY_ITEMS = BUG_SEVERITIES.map((severity) => ({
  value: severity,
  label: (
    <span className="inline-flex items-center gap-2">
      <BugSeverityBadge severity={severity} />
      <span className="sr-only">{BUG_SEVERITY_LABELS[severity]}</span>
    </span>
  ),
}))

export function BugSeveritySelect(props: FieldSelectProps<BugSeverity>) {
  return <OptionsSelect items={SEVERITY_ITEMS} {...props} />
}

const RESOLUTION_ITEMS: { value: BugResolution | typeof NONE; label: ReactNode }[] = [
  { value: NONE, label: <span className="text-muted-foreground">Sin indicar</span> },
  ...BUG_RESOLUTIONS.map((resolution) => ({
    value: resolution,
    label: BUG_RESOLUTION_LABELS[resolution],
  })),
]

/** How a bug was resolved, or not documented (`null`). */
export function BugResolutionSelect({
  value,
  onChange,
  ...props
}: FieldSelectProps<BugResolution | null>) {
  return (
    <OptionsSelect
      items={RESOLUTION_ITEMS}
      value={value ?? NONE}
      onChange={(next) => onChange(next === NONE ? null : next)}
      {...props}
    />
  )
}

const PRIORITY_ITEMS = TASK_PRIORITIES.map((priority) => ({
  value: priority,
  label: <TaskPriorityLabel priority={priority} />,
}))

export function TaskPrioritySelect(props: FieldSelectProps<TaskPriority>) {
  return <OptionsSelect items={PRIORITY_ITEMS} {...props} />
}

/** One of the members of the project, or nobody (`null`). */
export function TaskAssigneeSelect({
  projectId,
  value,
  onChange,
  ...props
}: FieldSelectProps<string | null> & { projectId: string }) {
  const members = useProjectMembers(projectId)
  const items = [
    {
      value: NONE,
      label: (
        <span className="inline-flex items-center gap-2 text-muted-foreground">
          <TaskAssigneeAvatar assignee={null} className="size-5" />
          Sin asignar
        </span>
      ),
    },
    ...(members.data ?? []).map((member) => ({
      value: member.id,
      label: (
        <span className="inline-flex min-w-0 items-center gap-2">
          <TaskAssigneeAvatar assignee={member} className="size-5" />
          <span className="truncate">{userDisplayName(member)}</span>
        </span>
      ),
    })),
  ]
  // The current assignee is listed even before the members load
  const known = value === null || items.some((item) => item.value === value)
  return (
    <OptionsSelect
      items={known ? items : [...items, { value, label: "…" }]}
      value={value ?? NONE}
      onChange={(next) => onChange(next === NONE ? null : next)}
      {...props}
    />
  )
}

/** The epic of a task or bug (by number), or none (`null`). */
export function TaskEpicSelect({
  projectId,
  value,
  onChange,
  ...props
}: FieldSelectProps<number | null> & { projectId: string }) {
  const epics = useTasks(projectId, { page: 1, pageSize: MAX_EPICS, types: ["epic"] })
  const items = [
    { value: NONE, label: <span className="text-muted-foreground">Sin épica</span> },
    ...(epics.data?.items ?? []).map((epic) => ({
      value: String(epic.number),
      label: (
        <span className="inline-flex min-w-0 items-center gap-2">
          <TaskTypeIcon type="epic" className="size-3.5" />
          <span className="font-mono text-muted-foreground">{epic.identifier}</span>
          <span className="truncate">{epic.title}</span>
        </span>
      ),
    })),
  ]
  const current = value === null ? NONE : String(value)
  const known = items.some((item) => item.value === current)
  return (
    <OptionsSelect
      items={known ? items : [...items, { value: current, label: "…" }]}
      value={current}
      onChange={(next) => onChange(next === NONE ? null : Number(next))}
      {...props}
    />
  )
}
