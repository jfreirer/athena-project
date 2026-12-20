import { ReferenceLine, Scatter, ScatterChart, CartesianGrid, XAxis, YAxis } from "recharts"

import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { ChartContainer, ChartTooltip, type ChartConfig } from "@/components/ui/chart"
import { useAnalysis } from "@/hooks/queries/analysis/use-analysis"
import { formatDuration, toHours } from "@/lib/duration"
import type { TimeRange } from "@/services/time/time.types"
import { PanelError, PanelSkeleton } from "./analysis-status"

const estimateChartConfig = {
  points: { label: "Tareas terminadas", color: "var(--chart-1)" },
} satisfies ChartConfig

type EstimatePoint = { key: string; title: string; estimate: number; actual: number }

/** A point of the chart: its task, and the estimate against the real time. */
function PointTooltip({ active, payload }: { active?: boolean; payload?: { payload?: EstimatePoint }[] }) {
  const point = payload?.[0]?.payload
  if (!active || !point) return null
  return (
    <div className="grid gap-1 rounded-lg border bg-background px-2.5 py-2 text-xs shadow-xl">
      <span className="font-mono font-medium">{point.key}</span>
      <span className="max-w-64 truncate">{point.title}</span>
      <span className="text-muted-foreground tabular-nums">
        Estimado {formatDuration(Math.round(point.estimate * 60))} · real{" "}
        {formatDuration(Math.round(point.actual * 60))}
      </span>
    </div>
  )
}

/** Finished tasks and bugs: the estimate against the time they took. Above the diagonal, they took more. */
export function EstimatesPanel({ projectId, range }: { projectId: string; range: TimeRange }) {
  const analysis = useAnalysis(projectId, range)
  if (analysis.isPending) return <PanelSkeleton />
  if (analysis.isError) return <PanelError error={analysis.error} />

  const points: EstimatePoint[] = analysis.data.estimates.points.map((point) => ({
    key: point.key,
    title: point.title,
    estimate: toHours(point.estimateMinutes),
    actual: toHours(point.actualMinutes),
  }))
  const max = Math.max(1, ...points.flatMap((point) => [point.estimate, point.actual]))
  const overEstimate = points.filter((point) => point.actual > point.estimate).length

  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Estimado frente a real</CardTitle>
        <CardDescription>Cada punto es una tarea o bug terminado en el periodo</CardDescription>
      </CardHeader>
      <CardContent>
        {points.length === 0 ? (
          <p className="text-sm text-muted-foreground">No hay tareas terminadas con estimación en el periodo.</p>
        ) : (
          <ChartContainer config={estimateChartConfig} className="aspect-auto h-80 w-full">
            <ScatterChart accessibilityLayer margin={{ left: -8, right: 16, top: 8 }}>
              <CartesianGrid />
              <XAxis
                type="number"
                dataKey="estimate"
                domain={[0, max]}
                name="Estimado"
                tickLine={false}
                axisLine={false}
                tickMargin={8}
              />
              <YAxis
                type="number"
                dataKey="actual"
                domain={[0, max]}
                name="Real"
                tickLine={false}
                axisLine={false}
                tickMargin={8}
              />
              <ChartTooltip cursor={false} content={<PointTooltip />} />
              <ReferenceLine
                segment={[
                  { x: 0, y: 0 },
                  { x: max, y: max },
                ]}
                stroke="var(--muted-foreground)"
                strokeDasharray="4 4"
              />
              <Scatter data={points} fill="var(--color-points)" />
            </ScatterChart>
          </ChartContainer>
        )}
      </CardContent>
      {points.length > 0 && (
        <CardFooter className="text-sm text-muted-foreground">
          {overEstimate} de {points.length} tomaron más tiempo del estimado
        </CardFooter>
      )}
    </Card>
  )
}
