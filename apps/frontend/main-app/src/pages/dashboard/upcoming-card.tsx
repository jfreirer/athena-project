import { Link } from "@tanstack/react-router"
import { CalendarCheckIcon } from "@phosphor-icons/react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useHomeTasks } from "@/hooks/queries/home/use-home"
import { formatNumber, localToday } from "@/lib/format"
import { cn } from "@/lib/utils"
import type { HomeTask } from "@/services/home/home.types"
import { TaskPriorityIcon, TaskTypeIcon } from "../tasks/task-badges"
import { CardEmpty, CardError, RowsSkeleton } from "./card-states"

const SHOWN = 6

const parseDay = (day: string) => {
  const [year, month, date] = day.split("-").map(Number)
  return new Date(year, month - 1, date)
}

const dayName = new Intl.DateTimeFormat("es-ES", { weekday: "long", day: "numeric", month: "short" })

/** "Hoy", "Mañana" or "viernes, 16 oct". */
function dayLabel(day: string) {
  const today = parseDay(localToday())
  const days = Math.round((parseDay(day).getTime() - today.getTime()) / 86_400_000)
  if (days === 0) return "Hoy"
  if (days === 1) return "Mañana"
  const label = dayName.format(parseDay(day))
  return label.charAt(0).toUpperCase() + label.slice(1)
}

/** "Hace 3 días", for an overdue task. */
function daysLate(day: string) {
  const days = Math.round((parseDay(localToday()).getTime() - parseDay(day).getTime()) / 86_400_000)
  return days === 1 ? "Ayer" : `Hace ${days} días`
}

function TaskLink({ task, trailing, late }: { task: HomeTask; trailing: string; late?: boolean }) {
  return (
    <li>
      <Link
        to="/projects/$projectId/tasks/$taskNumber"
        params={{ projectId: task.project.id, taskNumber: String(task.number) }}
        className="flex items-center gap-2 rounded-xl px-2 py-1.5 hover:bg-muted/60"
      >
        <TaskTypeIcon type={task.type} />
        <span className="shrink-0 font-mono text-xs text-muted-foreground">{task.identifier}</span>
        <span className="min-w-0 flex-1 truncate text-xs">{task.title}</span>
        <TaskPriorityIcon priority={task.priority} />
        <span
          className={cn(
            "w-20 shrink-0 text-right text-xs whitespace-nowrap text-muted-foreground",
            late && "font-medium text-destructive",
          )}
        >
          {trailing}
        </span>
      </Link>
    </li>
  )
}

/** Overdue tasks, and those due in the next 7 days grouped by day. */
export function UpcomingCard() {
  const overdue = useHomeTasks({ page: 1, pageSize: SHOWN, due: "overdue" })
  const upcoming = useHomeTasks({ page: 1, pageSize: SHOWN, due: "upcoming" })

  const failed = overdue.isError ? overdue : upcoming.isError ? upcoming : null
  const loading = overdue.isPending || upcoming.isPending
  const days = new Map<string, HomeTask[]>()
  for (const task of upcoming.data?.items ?? []) {
    const group = days.get(task.dueDate!) ?? []
    group.push(task)
    days.set(task.dueDate!, group)
  }

  return (
    <Card variant="flat" className="min-w-0">
      <CardHeader>
        <CardTitle className="text-base">Próximos vencimientos</CardTitle>
        <CardDescription>Lo que se te ha pasado y lo que vence en la próxima semana.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {failed ? (
          <CardError
            title="No se pudieron cargar los vencimientos"
            error={failed.error}
            onRetry={() => void failed.refetch()}
          />
        ) : loading ? (
          <RowsSkeleton rows={5} />
        ) : overdue.data!.total === 0 && upcoming.data!.total === 0 ? (
          <CardEmpty icon={CalendarCheckIcon} title="Sin vencimientos">
            No tienes tareas vencidas ni con fecha límite esta semana.
          </CardEmpty>
        ) : (
          <>
            {overdue.data!.total > 0 && (
              <section className="flex flex-col gap-1">
                <h3 className="px-2 text-xs font-medium text-destructive">
                  Vencidas · {formatNumber(overdue.data!.total)}
                </h3>
                <ul>
                  {overdue.data!.items.map((task) => (
                    <TaskLink key={task.id} task={task} trailing={daysLate(task.dueDate!)} late />
                  ))}
                </ul>
              </section>
            )}
            {[...days].map(([day, tasks]) => (
              <section key={day} className="flex flex-col gap-1">
                <h3 className="px-2 text-xs font-medium text-muted-foreground">{dayLabel(day)}</h3>
                <ul>
                  {tasks.map((task) => (
                    <TaskLink key={task.id} task={task} trailing={task.project.key} />
                  ))}
                </ul>
              </section>
            ))}
            {(overdue.data!.total > SHOWN || upcoming.data!.total > SHOWN) && (
              <p className="px-2 text-muted-foreground">
                Hay más vencimientos: revisa «Mis tareas».
              </p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  )
}
