import { useEffect, useRef, useState, type ReactNode } from "react"
import { useNavigate, useSearch } from "@tanstack/react-router"
import { MagnifyingGlassIcon, XIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectSeparator,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"
import { hasTaskFilters, type TaskSearch } from "@/lib/task-search"
import { useWorkflow } from "@/hooks/queries/workflows/use-workflow"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import { TaskStatusLabel, TaskTypeIcon } from "./task-badges"

const ALL = "all"

interface FilterSelectProps {
  label: string
  value: string
  onChange: (value: string) => void
  items: { value: string; label: ReactNode }[]
  /** Options after the first ones ("all", "mine"...), shown after a separator. */
  extraItems?: { value: string; label: ReactNode }[]
  className?: string
}

function FilterSelect({ label, value, onChange, items, extraItems = [], className }: FilterSelectProps) {
  const all = [...items, ...extraItems]
  // Unknown values (e.g. a member that left the project) still show something
  const known = all.some((item) => item.value === value)
  return (
    <Select
      items={known ? all : [...all, { value, label: "…" }]}
      value={value}
      onValueChange={(next) => next !== null && onChange(next)}
    >
      <SelectTrigger variant="pill" aria-label={label} className={className}>
        <SelectValue />
      </SelectTrigger>
      <SelectContent alignItemWithTrigger={false} align="start">
        <SelectGroup>
          {items.map((item) => (
            <SelectItem key={item.value} value={item.value}>
              {item.label}
            </SelectItem>
          ))}
        </SelectGroup>
        {extraItems.length > 0 && (
          <>
            <SelectSeparator />
            <SelectGroup>
              {extraItems.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectGroup>
          </>
        )}
      </SelectContent>
    </Select>
  )
}

interface TaskFiltersBarProps {
  projectId: string
  /** Status filter (the board shows statuses as columns instead). */
  showStatus?: boolean
  /** Epic filter (the backlog groups by epic instead). */
  showEpic?: boolean
  children?: ReactNode
}

/** Search and filters of the backlog and the board. They live in the URL. */
export function TaskFiltersBar({ projectId, showStatus, showEpic, children }: TaskFiltersBarProps) {
  const search: TaskSearch = useSearch({ strict: false })
  const navigate = useNavigate()
  const members = useProjectMembers(projectId)
  const workflow = useWorkflow(projectId)
  const epics = useTasks(projectId, { page: 1, pageSize: 100, types: ["epic"] }, { enabled: !!showEpic })

  const update = (patch: Partial<TaskSearch>) =>
    void navigate({
      to: ".",
      // A new filter starts again from the first page (backlog)
      search: (previous: TaskSearch & { page?: number }) => ({
        ...previous,
        ...patch,
        page: undefined,
      }),
      replace: true,
    })

  // The text goes to the URL once the user stops typing
  const [text, setText] = useState(search.q ?? "")
  const timer = useRef<number | undefined>(undefined)
  useEffect(() => () => window.clearTimeout(timer.current), [])
  const onTextChange = (value: string) => {
    setText(value)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => update({ q: value.trim() || undefined }), 300)
  }

  const clear = () => {
    window.clearTimeout(timer.current)
    setText("")
    update({ q: undefined, assignee: undefined, status: undefined, epic: undefined })
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <div className="relative w-full sm:w-56">
        <MagnifyingGlassIcon className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground" />
        <Input
          variant="pill"
          value={text}
          onChange={(event) => onTextChange(event.target.value)}
          placeholder="Buscar por título o número…"
          aria-label="Buscar tareas"
          className="pl-8"
        />
      </div>
      <FilterSelect
        label="Responsable"
        value={search.assignee ?? ALL}
        onChange={(value) => update({ assignee: value === ALL ? undefined : value })}
        className="w-44"
        items={[
          { value: ALL, label: "Cualquier responsable" },
          { value: "me", label: "Asignadas a mí" },
          { value: "none", label: "Sin asignar" },
        ]}
        extraItems={(members.data ?? []).map((member) => ({
          value: member.id,
          label: userDisplayName(member),
        }))}
      />
      {showStatus && (
        <FilterSelect
          label="Estado"
          value={search.status ?? ALL}
          onChange={(value) =>
            update({ status: value === ALL ? undefined : (value as TaskSearch["status"]) })
          }
          className="w-40"
          items={[
            { value: ALL, label: "Cualquier estado" },
            { value: "open", label: "Sin terminar" },
          ]}
          extraItems={(workflow.data?.statuses ?? []).map((status) => ({
            value: status.id,
            label: <TaskStatusLabel status={status} />,
          }))}
        />
      )}
      {showEpic && (
        <FilterSelect
          label="Épica"
          value={search.epic ? String(search.epic) : ALL}
          onChange={(value) => update({ epic: value === ALL ? undefined : Number(value) })}
          className="w-52"
          items={[{ value: ALL, label: "Todas las épicas" }]}
          extraItems={(epics.data?.items ?? []).map((epic) => ({
            value: String(epic.number),
            label: (
              <span className="inline-flex min-w-0 items-center gap-2">
                <TaskTypeIcon type="epic" className="size-3.5" />
                <span className="truncate">{epic.title}</span>
              </span>
            ),
          }))}
        />
      )}
      {(hasTaskFilters(search) || text) && (
        <Button variant="ghost" size="sm" onClick={clear}>
          <XIcon data-icon="inline-start" />
          Limpiar
        </Button>
      )}
      {children && <div className="ml-auto flex items-center gap-2">{children}</div>}
    </div>
  )
}
