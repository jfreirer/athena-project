import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from "recharts"

import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import { useAnalysis } from "@/hooks/queries/analysis/use-analysis"
import type { TimeRange } from "@/services/time/time.types"
import { PanelError, PanelSkeleton } from "./analysis-status"
import { weekLabel } from "./chart-format"

const flowChartConfig = {
  created: { label: "Creadas", color: "var(--chart-1)" },
  completed: { label: "Terminadas", color: "var(--chart-2)" },
} satisfies ChartConfig

/** Tasks and bugs created and finished each week of the period. */
export function FlowPanel({ projectId, range }: { projectId: string; range: TimeRange }) {
  const analysis = useAnalysis(projectId, range)
  if (analysis.isPending) return <PanelSkeleton />
  if (analysis.isError) return <PanelError error={analysis.error} />

  const { byWeek, createdTotal, completedTotal } = analysis.data.flow
  const data = byWeek.map((week) => ({
    week: week.weekStart,
    created: week.created,
    completed: week.completed,
  }))
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Flujo de tareas</CardTitle>
        <CardDescription>Tareas y bugs creados y terminados cada semana</CardDescription>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sin tareas en el periodo.</p>
        ) : (
          <ChartContainer config={flowChartConfig} className="aspect-auto h-72 w-full">
            <AreaChart accessibilityLayer data={data} margin={{ left: -16, right: 8 }}>
              <CartesianGrid vertical={false} />
              <XAxis
                dataKey="week"
                tickLine={false}
                axisLine={false}
                tickMargin={8}
                minTickGap={16}
                tickFormatter={weekLabel}
              />
              <YAxis tickLine={false} axisLine={false} tickMargin={8} allowDecimals={false} />
              <ChartTooltip
                cursor={false}
                content={
                  <ChartTooltipContent
                    indicator="dot"
                    labelFormatter={(_, payload) =>
                      payload?.[0] ? `Semana del ${weekLabel(String(payload[0].payload.week))}` : ""
                    }
                  />
                }
              />
              <ChartLegend content={<ChartLegendContent />} />
              <Area
                dataKey="completed"
                type="natural"
                fill="var(--color-completed)"
                fillOpacity={0.4}
                stroke="var(--color-completed)"
              />
              <Area
                dataKey="created"
                type="natural"
                fill="var(--color-created)"
                fillOpacity={0.4}
                stroke="var(--color-created)"
              />
            </AreaChart>
          </ChartContainer>
        )}
      </CardContent>
      {data.length > 0 && (
        <CardFooter className="text-sm text-muted-foreground">
          {createdTotal} creadas y {completedTotal} terminadas en el periodo
        </CardFooter>
      )}
    </Card>
  )
}
