import {
  CalendarBlankIcon,
  CheckCircleIcon,
  ClockIcon,
  KanbanIcon,
  ListChecksIcon,
  MinusIcon,
  TimerIcon,
  TrendDownIcon,
  TrendUpIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { CardError } from "./card-states"
import { useHomeSummary } from "@/hooks/queries/home/use-home"
import { formatDay, formatShare, plural } from "@/lib/format"
import { formatDuration } from "@/lib/duration"
import type { HomeSummary } from "@/services/home/home.types"

/** Hours logged this week against the week before, as a badge. */
function timeTrend(week: number, previous: number): Kpi["badge"] {
  if (previous === 0) return week > 0 ? { text: "Nueva semana", icon: TrendUpIcon } : { text: "Sin registros", icon: MinusIcon }
  const change = Math.round(((week - previous) / previous) * 100)
  if (change === 0) return { text: "Igual que la anterior", icon: MinusIcon }
  return change > 0
    ? { text: `+${change} %`, icon: TrendUpIcon }
    : { text: `${change} %`, icon: TrendDownIcon }
}

function buildKpis(summary: HomeSummary): Kpi[] {
  const { openTasks, inProgressTasks, overdueTasks, upcomingTasks } = summary
  return [
    {
      label: "Tareas abiertas",
      value: openTasks,
      badge: { text: plural(summary.projects, "proyecto", "proyectos"), icon: KanbanIcon },
      headline: {
        text: openTasks ? `${inProgressTasks} en curso` : "Sin trabajo pendiente",
        icon: ListChecksIcon,
      },
      detail: "Asignadas a ti y sin terminar",
    },
    {
      label: "En curso",
      value: inProgressTasks,
      badge: { text: formatShare(inProgressTasks, openTasks), icon: TimerIcon },
      headline: {
        text: inProgressTasks ? "Trabajando ahora" : "Nada en curso",
        icon: TimerIcon,
      },
      detail: "Del total de tus tareas abiertas",
    },
    {
      label: "Vencidas",
      value: overdueTasks,
      badge: { text: plural(upcomingTasks, "próxima", "próximas"), icon: CalendarBlankIcon },
      headline: overdueTasks
        ? { text: "Requieren atención", icon: WarningCircleIcon, tone: "warning" }
        : { text: "Todo al día", icon: CheckCircleIcon },
      detail: "Con la fecha límite pasada",
    },
    {
      label: "Horas esta semana",
      value: summary.loggedMinutesWeek,
      display: formatDuration(summary.loggedMinutesWeek),
      badge: timeTrend(summary.loggedMinutesWeek, summary.loggedMinutesPrevWeek),
      headline: {
        text: `Semana pasada: ${formatDuration(summary.loggedMinutesPrevWeek)}`,
        icon: ClockIcon,
      },
      detail: `Desde el lunes ${formatDay(summary.weekStart)}`,
    },
  ]
}

/** The figures of the current user at a glance. */
export function HomeKpis() {
  const summary = useHomeSummary()

  if (summary.isError) {
    return (
      <CardError
        title="No se pudo cargar tu resumen"
        error={summary.error}
        onRetry={() => void summary.refetch()}
      />
    )
  }
  return <KpiCards kpis={summary.data && buildKpis(summary.data)} />
}
