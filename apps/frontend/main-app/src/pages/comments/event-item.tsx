import type { ReactNode } from "react"
import {
  ArrowsClockwiseIcon,
  BugIcon,
  CalendarBlankIcon,
  FlagIcon,
  HourglassIcon,
  PlusIcon,
  TextTIcon,
  TreeStructureIcon,
  UserCircleIcon,
  type Icon,
} from "@phosphor-icons/react"

import { formatDuration } from "@/lib/duration"
import { formatDateTime, formatDay, formatRelative } from "@/lib/format"
import type { TaskEvent, TaskEventReason } from "@/services/comments/comments.types"
import {
  BUG_RESOLUTION_LABELS,
  BUG_SEVERITY_LABELS,
  TASK_PRIORITY_LABELS,
  taskTypeWords,
  userDisplayName,
} from "@/services/tasks/tasks.mappers"
import type { BugResolution, BugSeverity, TaskPriority, TaskType } from "@/services/tasks/tasks.types"
import type { StatusCategory } from "@/services/workflows/workflows.types"
import { TaskStatusLabel } from "../tasks/task-badges"

type StatusSnapshot = { name: string; category: StatusCategory }
type UserSnapshot = { name: string }
type ParentSnapshot = { number: number; title: string; type: TaskType }

const REASONS: Record<TaskEventReason, string> = {
  status_deleted: "se eliminó su estado",
  epic_deleted: "se eliminó la épica",
  member_left: "dejó el proyecto",
}

function Value({ children }: { children: ReactNode }) {
  return <span className="font-medium text-foreground">{children}</span>
}

/** What happened, as a sentence (without the actor), and its icon. */
function describeEvent(event: TaskEvent, projectKey: string): { icon: Icon; text: ReactNode } {
  const { kind, data } = event
  if (kind === "created") {
    return { icon: PlusIcon, text: <>creó {taskTypeWords((data.type ?? "task") as TaskType).the}</> }
  }

  const from = data.from as never
  const to = data.to as never
  // "de la épica" / "del bug", "a la tarea" / "al bug"
  const withNoun = (preposition: "a" | "de", value: ParentSnapshot) => {
    const noun = taskTypeWords(value.type).the
    return noun.startsWith("el ") ? `${preposition === "a" ? "al" : "del"} ${noun.slice(3)}` : `${preposition} ${noun}`
  }
  const parent = (value: ParentSnapshot) => (
    <Value>
      {projectKey}-{value.number} {value.title}
    </Value>
  )
  const changed = (what: string, render: (value: never) => ReactNode, empty = "nada") => (
    <>
      cambió {what} de {from === null ? empty : render(from)} a {to === null ? empty : render(to)}
    </>
  )

  if (kind === "bug_changed") {
    switch (data.field) {
      case "severity":
        return {
          icon: BugIcon,
          text: changed("la severidad", (v: BugSeverity) => <Value>{BUG_SEVERITY_LABELS[v]}</Value>),
        }
      case "steps_to_reproduce":
        return { icon: BugIcon, text: <>actualizó los pasos para reproducir</> }
      case "environment":
        return {
          icon: BugIcon,
          text: to === null ? <>quitó el entorno</> : <>cambió el entorno a <Value>«{to}»</Value></>,
        }
      case "resolution":
        return {
          icon: BugIcon,
          text:
            to === null ? (
              <>quitó la resolución</>
            ) : (
              <>marcó la resolución como <Value>{BUG_RESOLUTION_LABELS[to as BugResolution]}</Value></>
            ),
        }
      case "root_cause":
        return { icon: BugIcon, text: <>actualizó la causa raíz</> }
      case "resolution_summary":
        return { icon: BugIcon, text: <>actualizó la solución aplicada</> }
      case "fixed_in_version":
        return {
          icon: BugIcon,
          text:
            to === null ? <>quitó la versión corregida</> : <>cambió la versión corregida a <Value>{to}</Value></>,
        }
      default:
        return {
          icon: BugIcon,
          text:
            to === null ? <>quitó la versión afectada</> : <>cambió la versión afectada a <Value>{to}</Value></>,
        }
    }
  }

  switch (data.field) {
    case "title":
      return { icon: TextTIcon, text: <>cambió el título de <Value>«{from}»</Value> a <Value>«{to}»</Value></> }
    case "description":
      return { icon: TextTIcon, text: <>actualizó la descripción</> }
    case "status":
      return {
        icon: ArrowsClockwiseIcon,
        text: (
          <>
            cambió el estado de <TaskStatusLabel status={from as StatusSnapshot} /> a{" "}
            <TaskStatusLabel status={to as StatusSnapshot} />
          </>
        ),
      }
    case "priority":
      return {
        icon: FlagIcon,
        text: changed("la prioridad", (v: TaskPriority) => <Value>{TASK_PRIORITY_LABELS[v]}</Value>),
      }
    case "assignee":
      return {
        icon: UserCircleIcon,
        text:
          from === null ? (
            <>asignó a <Value>{(to as UserSnapshot).name}</Value></>
          ) : to === null ? (
            <>quitó la asignación a <Value>{(from as UserSnapshot).name}</Value></>
          ) : (
            changed("el responsable", (v: UserSnapshot) => <Value>{v.name}</Value>)
          ),
      }
    case "due_date":
      return {
        icon: CalendarBlankIcon,
        text:
          to === null ? (
            <>quitó la fecha límite</>
          ) : from === null ? (
            <>puso la fecha límite el <Value>{formatDay(to)}</Value></>
          ) : (
            changed("la fecha límite", (v: string) => <Value>{formatDay(v)}</Value>)
          ),
      }
    case "parent":
      return {
        icon: TreeStructureIcon,
        text:
          to === null ? (
            <>sacó {withNoun("de", from)} {parent(from)}</>
          ) : from === null ? (
            <>movió {withNoun("a", to)} {parent(to)}</>
          ) : (
            <>cambió de {parent(from)} a {parent(to)}</>
          ),
      }
    case "estimate":
      return {
        icon: HourglassIcon,
        text:
          to === null ? (
            <>quitó la estimación</>
          ) : from === null ? (
            <>estimó en <Value>{formatDuration(to)}</Value></>
          ) : (
            changed("la estimación", (v: number) => <Value>{formatDuration(v)}</Value>)
          ),
      }
    default:
      return { icon: ArrowsClockwiseIcon, text: <>cambió {data.field}</> }
  }
}

/** What happened, as an inline icon and sentence (without the actor): for feeds. */
export function EventDescription({ event, projectKey }: { event: TaskEvent; projectKey: string }) {
  const { icon: EventIcon, text } = describeEvent(event, projectKey)
  return (
    <>
      <EventIcon className="size-3.5 shrink-0" aria-hidden />
      <span>{text}</span>
      {event.data.reason && <span>({REASONS[event.data.reason]})</span>}
    </>
  )
}

/** A history event as a compact line: icon, who, what and when. */
export function EventItem({ event, projectKey }: { event: TaskEvent; projectKey: string }) {
  const { icon: EventIcon, text } = describeEvent(event, projectKey)
  return (
    <div className="flex gap-3 text-xs text-muted-foreground">
      <span className="flex size-7 shrink-0 items-center justify-center">
        <EventIcon className="size-3.5" aria-hidden />
      </span>
      <p className="flex min-w-0 flex-wrap items-center gap-x-1 gap-y-0.5 py-1">
        <Value>{userDisplayName(event.actor)}</Value>
        {text}
        {event.data.reason && <span>({REASONS[event.data.reason]})</span>}
        <span aria-hidden>·</span>
        <time dateTime={event.createdAt} title={formatDateTime(event.createdAt)}>
          {formatRelative(event.createdAt)}
        </time>
      </p>
    </div>
  )
}
