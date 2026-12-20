import { Label, Pie, PieChart } from "recharts"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import { Skeleton } from "@/components/ui/skeleton"
import { formatNumber, plural } from "@/lib/format"
import { ITEM_STATUS_LABELS, SOURCE_TYPE_LABELS } from "@/services/indexing/indexing.labels"
import type { IndexSourceType, TypeSummary } from "@/services/indexing/indexing.types"
import { SOURCE_TYPE_COLORS } from "./index-chart-colors"

/** Every state but indexed, from the worst. Excluded is deliberate, so it is not counted as a problem. */
const ISSUE_STATES = ["failed", "not_indexed", "pending", "excluded"] as const

const chartConfig = Object.fromEntries(
  Object.entries(SOURCE_TYPE_LABELS).map(([type, label]) => [
    type,
    { label, color: SOURCE_TYPE_COLORS[type as IndexSourceType] },
  ]),
) satisfies ChartConfig

/**
 * Items that are not indexed, per type of content: failed, not indexed yet, queued and
 * excluded (the last one on purpose, so it does not count as needing attention). The tooltip
 * of each slice breaks it down by state.
 */
export function IndexIssuesChart({ types }: { types: TypeSummary[] | undefined }) {
  if (!types) return <Skeleton className="h-80 rounded-xl" />

  const rows = types.map((summary) => ({
    // Not `type`: the legend reads that key from its own items first, where it is the icon shape
    sourceType: summary.sourceType,
    failed: summary.failed,
    not_indexed: summary.notIndexed,
    pending: summary.pending,
    excluded: summary.excluded,
    count: summary.failed + summary.notIndexed + summary.pending + summary.excluded,
    fill: `var(--color-${summary.sourceType})`,
  }))
  // One slice per type, only those with items (an empty slice would draw a stray line)
  const data = rows.filter((row) => row.count > 0)
  const total = rows.reduce((sum, row) => sum + row.failed + row.not_indexed + row.pending, 0)
  const failed = rows.reduce((sum, row) => sum + row.failed, 0)
  const excluded = rows.reduce((sum, row) => sum + row.excluded, 0)
  const shown = total + excluded
  const excludedNote = excluded > 0 ? ` ${plural(excluded, "excluido", "excluidos")} a propósito.` : ""

  return (
    <Card variant="flat" className="h-full">
      <CardHeader>
        <CardTitle>Elementos sin indexar y excluidos</CardTitle>
        <CardDescription>
          {total === 0
            ? "Todo el contenido está indexado o excluido."
            : `${plural(total, "elemento necesita", "elementos necesitan")} atención${
                failed > 0 ? `, ${formatNumber(failed)} con error` : ""
              }.`}
          {excludedNote}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="py-24 text-center text-muted-foreground">No hay elementos sin indexar ni excluidos.</p>
        ) : (
          <ChartContainer config={chartConfig} className="aspect-auto h-80 w-full">
            <PieChart>
              <ChartTooltip
                cursor={false}
                content={
                  <ChartTooltipContent
                    hideLabel
                    nameKey="sourceType"
                    formatter={(_value, _name, item) => {
                      const row = item.payload as (typeof rows)[number]
                      return (
                        <div className="flex w-full flex-col gap-1">
                          <div className="flex items-center justify-between gap-4 font-medium">
                            <span>{SOURCE_TYPE_LABELS[row.sourceType]}</span>
                            <span className="font-mono tabular-nums">{formatNumber(row.count)}</span>
                          </div>
                          {ISSUE_STATES.filter((state) => row[state] > 0).map((state) => (
                            <div
                              key={state}
                              className="flex items-center justify-between gap-4 text-muted-foreground"
                            >
                              <span>{ITEM_STATUS_LABELS[state]}</span>
                              <span className="font-mono tabular-nums">{formatNumber(row[state])}</span>
                            </div>
                          ))}
                        </div>
                      )
                    }}
                  />
                }
              />
              <Pie
                data={data}
                dataKey="count"
                nameKey="sourceType"
                innerRadius="38%"
                outerRadius="62%"
                strokeWidth={4}
                isAnimationActive={false}
                // The name and count of each slice, outside the ring, instead of a legend
                labelLine
                label={({ x, y, textAnchor, payload }) => {
                  const row = payload as (typeof rows)[number]
                  return (
                    <text x={x} y={y} textAnchor={textAnchor} dominantBaseline="central">
                      <tspan x={x} dy="-0.4em" className="fill-foreground text-xs font-medium">
                        {SOURCE_TYPE_LABELS[row.sourceType]}
                      </tspan>
                      <tspan x={x} dy="1.3em" className="fill-muted-foreground text-xs tabular-nums">
                        {formatNumber(row.count)}
                      </tspan>
                    </text>
                  )
                }}
              >
                <Label
                  content={({ viewBox }) => {
                    if (!viewBox || !("cx" in viewBox)) return null
                    return (
                      <text x={viewBox.cx} textAnchor="middle" dominantBaseline="central">
                        {/* The number and its caption are centred together on the ring */}
                        <tspan
                          x={viewBox.cx}
                          y={(viewBox.cy ?? 0) - 10}
                          className="fill-foreground text-3xl font-semibold tabular-nums"
                        >
                          {formatNumber(shown)}
                        </tspan>
                        <tspan
                          x={viewBox.cx}
                          y={(viewBox.cy ?? 0) + 14}
                          className="fill-muted-foreground text-xs"
                        >
                          {shown === 1 ? "elemento" : "elementos"}
                        </tspan>
                      </text>
                    )
                  }}
                />
              </Pie>
            </PieChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  )
}
