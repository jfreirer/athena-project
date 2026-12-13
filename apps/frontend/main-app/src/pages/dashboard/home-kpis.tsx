import {
  CalendarBlankIcon,
  CheckCircleIcon,
  KanbanIcon,
  ListChecksIcon,
  TimerIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { CardError } from "./card-states"
import { useHomeSummary } from "@/hooks/queries/home/use-home"
import { formatShare, plural } from "@/lib/format"
import type { HomeSummary } from "@/services/home/home.types"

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
  return <KpiCards kpis={summary.data && buildKpis(summary.data)} columns={3} />
}
