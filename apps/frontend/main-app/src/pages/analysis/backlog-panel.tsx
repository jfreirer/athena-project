import { ListBulletsIcon, TargetIcon, WarningIcon } from "@phosphor-icons/react"
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"

import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { ChartContainer, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/ui/chart"
import { useAnalysis } from "@/hooks/queries/analysis/use-analysis"
import type { TimeRange } from "@/services/time/time.types"
import { PanelError, PanelSkeleton } from "./analysis-status"

const backlogChartConfig = {
  count: { label: "Tareas", color: "var(--chart-1)" },
} satisfies ChartConfig

/** Tasks and bugs created in the period, by their status now, and what is missing in them. */
export function BacklogPanel({ projectId, range }: { projectId: string; range: TimeRange }) {
  const analysis = useAnalysis(projectId, range)
  if (analysis.isPending) return <PanelSkeleton />
  if (analysis.isError) return <PanelError error={analysis.error} />

  const backlog = analysis.data.backlog
  const data = backlog.byStatus.map((status) => ({ status: status.name, count: status.count }))
  const kpis: Kpi[] = [
    {
      label: "Vencidas",
      value: backlog.overdue,
      display: String(backlog.overdue),
      badge: { text: "Abiertas" },
      headline: { text: "Pasada su fecha límite", icon: WarningIcon, tone: "warning" },
      detail: "Sin terminar y con la fecha límite pasada",
    },
    {
      label: "Sin estimar",
      value: backlog.withoutEstimate,
      display: String(backlog.withoutEstimate),
      badge: { text: "Abiertas" },
      headline: { text: "Sin tiempo previsto", icon: TargetIcon },
      detail: "Sin terminar y sin estimación",
    },
    {
      label: "Sin descripción",
      value: backlog.withoutDescription,
      display: String(backlog.withoutDescription),
      badge: { text: "Todas" },
      headline: { text: "Sin contexto", icon: ListBulletsIcon },
      detail: "Vacía o en blanco",
    },
  ]

  return (
    <div className="flex flex-col gap-6">
      <KpiCards kpis={kpis} columns={3} />
      <Card variant="flat">
        <CardHeader>
          <CardTitle>Tareas por estado</CardTitle>
          <CardDescription>Tareas y bugs creados en el periodo, según su estado actual</CardDescription>
        </CardHeader>
        <CardContent>
          {backlog.total === 0 ? (
            <p className="text-sm text-muted-foreground">No hay tareas creadas en el periodo.</p>
          ) : (
            <ChartContainer config={backlogChartConfig} className="aspect-auto h-72 w-full">
              <BarChart accessibilityLayer data={data} margin={{ left: -16, right: 8 }}>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="status" tickLine={false} axisLine={false} tickMargin={8} />
                <YAxis tickLine={false} axisLine={false} tickMargin={8} allowDecimals={false} />
                <ChartTooltip cursor={false} content={<ChartTooltipContent hideLabel />} />
                <Bar dataKey="count" fill="var(--color-count)" radius={4} />
              </BarChart>
            </ChartContainer>
          )}
        </CardContent>
        {backlog.total > 0 && (
          <CardFooter className="text-sm text-muted-foreground">{backlog.total} tareas y bugs en total</CardFooter>
        )}
      </Card>
    </div>
  )
}
