import { Label, LabelList, PolarGrid, PolarRadiusAxis, RadialBar, RadialBarChart } from "recharts"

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
import { formatNumber } from "@/lib/format"
import { SOURCE_TYPE_LABELS } from "@/services/indexing/indexing.labels"
import type { IndexSourceType, TypeSummary } from "@/services/indexing/indexing.types"
import { SOURCE_TYPE_COLORS } from "./index-chart-colors"

const chartConfig = Object.fromEntries(
  Object.entries(SOURCE_TYPE_LABELS).map(([type, label]) => [
    type,
    { label, color: SOURCE_TYPE_COLORS[type as IndexSourceType] },
  ]),
) satisfies ChartConfig

/** Indexed over expected: excluded content is not expected to be indexed. */
function coverage(summary: TypeSummary) {
  const expected = summary.total - summary.excluded
  return { expected, percent: expected > 0 ? Math.round((summary.indexed / expected) * 100) : 100 }
}

/**
 * Indexing level of each type of content as concentric radial bars, each one labelled with
 * its type and percentage, with the overall level in the centre.
 */
export function IndexRadialChart({ types }: { types: TypeSummary[] | undefined }) {
  if (!types) return <Skeleton className="h-80 rounded-xl" />

  const data = types.map((summary) => {
    const { expected, percent } = coverage(summary)
    return {
      type: summary.sourceType,
      label: `${SOURCE_TYPE_LABELS[summary.sourceType]} ${percent}%`,
      name: SOURCE_TYPE_LABELS[summary.sourceType],
      percent,
      indexed: summary.indexed,
      expected,
      fill: SOURCE_TYPE_COLORS[summary.sourceType],
    }
  })
  const totalExpected = data.reduce((sum, item) => sum + item.expected, 0)
  const totalIndexed = data.reduce((sum, item) => sum + item.indexed, 0)
  const overall = totalExpected > 0 ? Math.round((totalIndexed / totalExpected) * 100) : 100

  return (
    <Card variant="flat" className="h-full">
      <CardHeader>
        <CardTitle>Nivel de indexación</CardTitle>
        <CardDescription>
          Porcentaje de cada tipo de contenido ya disponible para la búsqueda y el agente. No cuenta lo
          excluido.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ChartContainer config={chartConfig} className="mx-auto aspect-square max-h-72 w-full">
          <RadialBarChart
            data={data}
            startAngle={90}
            endAngle={-270}
            innerRadius="25%"
            outerRadius="100%"
            barSize={22}
          >
            <PolarGrid gridType="circle" radialLines={false} />
            <ChartTooltip
              cursor={false}
              content={
                <ChartTooltipContent
                  hideLabel
                  nameKey="type"
                  formatter={(_value, _name, item) => {
                    const row = item.payload as (typeof data)[number]
                    return (
                      <div className="flex w-full items-center justify-between gap-4">
                        <span>{row.name}</span>
                        <span className="font-mono font-medium tabular-nums">
                          {formatNumber(row.indexed)} / {formatNumber(row.expected)}
                        </span>
                      </div>
                    )
                  }}
                />
              }
            />
            <RadialBar dataKey="percent" background cornerRadius={11} isAnimationActive={false}>
              <LabelList
                dataKey="label"
                position="insideStart"
                className="fill-white text-[0.6875rem] font-medium"
              />
            </RadialBar>
            <PolarRadiusAxis tick={false} tickLine={false} axisLine={false} domain={[0, 100]}>
              <Label
                content={({ viewBox }) => {
                  if (!viewBox || !("cx" in viewBox)) return null
                  return (
                    <text x={viewBox.cx} y={viewBox.cy} textAnchor="middle" dominantBaseline="middle">
                      <tspan
                        x={viewBox.cx}
                        y={viewBox.cy}
                        className="fill-foreground text-2xl font-semibold tabular-nums"
                      >
                        {overall}%
                      </tspan>
                      <tspan
                        x={viewBox.cx}
                        y={(viewBox.cy ?? 0) + 18}
                        className="fill-muted-foreground text-[0.6875rem]"
                      >
                        indexado
                      </tspan>
                    </text>
                  )
                }}
              />
            </PolarRadiusAxis>
          </RadialBarChart>
        </ChartContainer>
      </CardContent>
    </Card>
  )
}
