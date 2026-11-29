import { useNavigate, useSearch } from "@tanstack/react-router"
import {
  CalendarBlankIcon,
  ClockIcon,
  GaugeIcon,
  TargetIcon,
  TrendUpIcon,
  UsersIcon,
  WarningCircleIcon,
  WarningIcon,
} from "@phosphor-icons/react"
import {
  Area,
  AreaChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  XAxis,
  YAxis,
} from "recharts"

import { DateRangePicker } from "@/components/date-picker"
import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { useTimeReport } from "@/hooks/queries/time/use-time"
import { formatDuration, toHours } from "@/lib/duration"
import { formatShare, plural } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import {
  TIME_RANGE_LABELS,
  TIME_RANGE_PRESETS,
  toTimeRange,
  type TimeRangePreset,
  type TimeRangeSearch,
} from "@/lib/time-range"
import { cn } from "@/lib/utils"
import { weekLabel } from "./chart-format"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import type { TimeRange, TimeReport } from "@/services/time/time.types"

const RANGE_ITEMS = TIME_RANGE_PRESETS.map((preset) => ({
  value: preset,
  label: TIME_RANGE_LABELS[preset],
}))

/** Period selector of the report; it lives in the URL. */
export function RangeFilter() {
  const search: TimeRangeSearch = useSearch({ strict: false })
  const navigate = useNavigate()
  const preset = search.range ?? "all"
  const update = (next: TimeRangeSearch) =>
    void navigate({ to: ".", search: (previous: TimeRangeSearch) => ({ ...previous, ...next }), replace: true })

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select
        items={RANGE_ITEMS}
        value={preset}
        onValueChange={(value) => {
          if (!value) return
          const range = value as TimeRangePreset
          if (range === "custom") {
            // Start from the dates of the current preset
            const current = toTimeRange(search)
            update({ range, from: current.from, to: current.to })
          } else update({ range: range === "all" ? undefined : range, from: undefined, to: undefined })
        }}
      >
        <SelectTrigger variant="pill" aria-label="Periodo" className="w-48">
          <CalendarBlankIcon />
          <SelectValue />
        </SelectTrigger>
        <SelectContent alignItemWithTrigger={false} align="start">
          <SelectGroup>
            {RANGE_ITEMS.map((item) => (
              <SelectItem key={item.value} value={item.value}>
                {item.label}
              </SelectItem>
            ))}
          </SelectGroup>
        </SelectContent>
      </Select>
      {preset === "custom" && (
        <DateRangePicker
          from={search.from}
          to={search.to}
          onChange={({ from, to }) => update({ from, to })}
          aria-label="Fechas del periodo"
        />
      )}
    </div>
  )
}

function toKpis(report: TimeReport): Kpi[] {
  const weeks = report.byWeek.length
  const consumed = report.estimateMinutes ? report.loggedOnEstimatedMinutes / report.estimateMinutes : 0
  const over = report.estimateMinutes > 0 && report.loggedOnEstimatedMinutes > report.estimateMinutes
  return [
    {
      label: "Horas registradas",
      value: report.totalMinutes,
      display: formatDuration(report.totalMinutes),
      badge: { text: plural(report.entryCount, "registro", "registros") },
      headline: {
        text: `${plural(report.byUser.length, "persona", "personas")}`,
        icon: UsersIcon,
      },
      detail: "Tiempo dedicado en el periodo",
    },
    {
      label: "Estimado",
      value: report.estimateMinutes,
      display: formatDuration(report.estimateMinutes),
      badge: { text: "Tareas y bugs" },
      headline: { text: "Previsión total del proyecto", icon: TargetIcon },
      detail: "Suma de las estimaciones",
    },
    {
      label: "Consumido del estimado",
      value: consumed,
      display: report.estimateMinutes ? formatShare(report.loggedOnEstimatedMinutes, report.estimateMinutes) : "—",
      badge: { text: formatDuration(report.loggedOnEstimatedMinutes) },
      headline: over
        ? { text: "Por encima de lo estimado", icon: WarningIcon, tone: "warning" }
        : { text: "Dentro de lo estimado", icon: GaugeIcon },
      detail: "Horas en tareas estimadas frente a su estimación",
    },
    {
      label: "Media semanal",
      value: weeks ? report.totalMinutes / weeks : 0,
      display: formatDuration(weeks ? Math.round(report.totalMinutes / weeks) : 0),
      badge: { text: plural(weeks, "semana", "semanas") },
      headline: { text: "Ritmo del equipo", icon: TrendUpIcon },
      detail: "Horas registradas por semana",
    },
  ]
}

const MAX_PEOPLE_SLICES = 5

/** A color per person: hues spaced by the golden angle, so each index gets a different one. */
function personColor(index: number) {
  return `oklch(0.65 0.18 ${(index * 137.508) % 360})`
}

/** Hours (a chart value) as the duration the tooltips show. */
function hoursLabel(hours: number) {
  return formatDuration(Math.round(hours * 60))
}

/** A tooltip row with the color and the name of its series, and its value. */
function tooltipRow(config: ChartConfig) {
  return (value: unknown, name: unknown) => {
    const key = String(name)
    return (
      <div className="flex w-full items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 text-muted-foreground">
          <span className="size-2.5 shrink-0 rounded-[2px]" style={{ background: `var(--color-${key})` }} />
          {config[key]?.label ?? key}
        </span>
        <span className="font-mono font-medium text-foreground tabular-nums">
          {hoursLabel(Number(value))}
        </span>
      </div>
    )
  }
}

/** The people with the most time, one line each; the rest is grouped as "Otros". */
function weekSeries(report: TimeReport) {
  const people = [...report.byUser]
    .sort((a, b) => b.minutes - a.minutes)
    .slice(0, MAX_PEOPLE_SLICES)
    .map((row, index) => ({
      key: `person${index}`,
      userId: row.user.id,
      name: userDisplayName(row.user),
      color: personColor(index),
    }))
  const topIds = new Set(people.map((person) => person.userId))
  const hasOthers = report.byUser.length > people.length
  const series = hasOthers
    ? [...people, { key: "others", userId: null, name: "Otros", color: "var(--muted-foreground)" }]
    : people

  const minutes = new Map<string, number>()
  const othersByWeek = new Map<string, number>()
  for (const row of report.byUserWeek) {
    if (topIds.has(row.user.id)) {
      const key = `${row.user.id}|${row.weekStart}`
      minutes.set(key, (minutes.get(key) ?? 0) + row.minutes)
    } else {
      othersByWeek.set(row.weekStart, (othersByWeek.get(row.weekStart) ?? 0) + row.minutes)
    }
  }

  const data = report.byWeek.map((week) => {
    const row: Record<string, string | number> = { week: week.weekStart }
    for (const person of people) {
      row[person.key] = toHours(minutes.get(`${person.userId}|${week.weekStart}`) ?? 0)
    }
    if (hasOthers) row.others = toHours(othersByWeek.get(week.weekStart) ?? 0)
    return row
  })
  const config: ChartConfig = Object.fromEntries(
    series.map((entry) => [entry.key, { label: entry.name, color: entry.color }]),
  )
  return { series, data, config }
}

function WeeksChart({ report }: { report: TimeReport }) {
  const { series, data, config } = weekSeries(report)
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Horas por semana y persona</CardTitle>
        <CardDescription>Una capa por persona; semanas de lunes a domingo</CardDescription>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sin horas en el periodo.</p>
        ) : (
          <ChartContainer config={config} className="aspect-auto h-72 w-full">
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
                    formatter={tooltipRow(config)}
                  />
                }
              />
              <ChartLegend content={<ChartLegendContent />} />
              {series.map((entry) => (
                <Area
                  key={entry.key}
                  dataKey={entry.key}
                  type="natural"
                  fill={`var(--color-${entry.key})`}
                  fillOpacity={0.3}
                  stroke={`var(--color-${entry.key})`}
                />
              ))}
            </AreaChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  )
}

const radarChartConfig = {
  hours: { label: "Horas", color: "var(--chart-1)" },
} satisfies ChartConfig

/** A person's name on a radar axis, in up to two lines so it stays inside the chart. */
function AxisName({
  x,
  y,
  textAnchor,
  payload,
}: {
  x?: number | string
  y?: number | string
  textAnchor?: "start" | "middle" | "end" | "inherit"
  payload?: { value?: string }
}) {
  const lines: string[] = []
  for (const word of String(payload?.value ?? "").split(" ")) {
    const last = lines.length - 1
    if (last < 0) lines.push(word)
    else if (lines.length < 2 && `${lines[last]} ${word}`.length <= 14) lines[last] += ` ${word}`
    else if (lines.length < 2) lines.push(word)
    else lines[last] += ` ${word}`
  }
  return (
    <text x={x} y={y} textAnchor={textAnchor} className="fill-muted-foreground text-xs">
      {lines.map((line, index) => (
        <tspan key={index} x={x} dy={index === 0 ? 0 : 14}>
          {line}
        </tspan>
      ))}
    </text>
  )
}

/** One axis per row (a person, an epic); the hours of each axis in one polygon. */
function RadarBreakdown({
  title,
  description,
  rows,
  totalMinutes,
  emptyText,
}: {
  title: string
  description: string
  rows: { label: string; hours: number }[]
  totalMinutes: number
  emptyText: string
}) {
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        {rows.length === 0 ? (
          <p className="text-sm text-muted-foreground">{emptyText}</p>
        ) : (
          <ChartContainer config={radarChartConfig} className="mx-auto aspect-square max-h-96">
            <RadarChart data={rows} margin={{ top: 24, right: 48, bottom: 24, left: 48 }}>
              <ChartTooltip
                cursor={false}
                content={
                  <ChartTooltipContent
                    hideLabel
                    formatter={(value, _name, item) => (
                      <div className="flex w-full items-center justify-between gap-2">
                        <span className="text-muted-foreground">{String(item.payload?.label ?? "")}</span>
                        <span className="font-mono font-medium text-foreground tabular-nums">
                          {hoursLabel(Number(value))}
                        </span>
                      </div>
                    )}
                  />
                }
              />
              <PolarGrid className="fill-(--color-hours) opacity-20" />
              <PolarAngleAxis dataKey="label" tick={(props) => <AxisName {...props} />} />
              <Radar dataKey="hours" fill="var(--color-hours)" fillOpacity={0.5} />
            </RadarChart>
          </ChartContainer>
        )}
      </CardContent>
      {rows.length > 0 && (
        <CardFooter className="text-sm text-muted-foreground">
          Total registrado: {formatDuration(totalMinutes)}
        </CardFooter>
      )}
    </Card>
  )
}

function PeopleChart({ report }: { report: TimeReport }) {
  const sorted = [...report.byUser].sort((a, b) => b.minutes - a.minutes)
  const others = sorted.slice(MAX_PEOPLE_SLICES).reduce((sum, row) => sum + row.minutes, 0)
  const rows = [
    ...sorted.slice(0, MAX_PEOPLE_SLICES).map((row) => ({
      label: userDisplayName(row.user),
      hours: toHours(row.minutes),
    })),
    ...(others > 0 ? [{ label: "Otros", hours: toHours(others) }] : []),
  ]
  return (
    <RadarBreakdown
      title="Por persona"
      description="Horas registradas en el periodo, una por persona"
      rows={rows}
      totalMinutes={report.totalMinutes}
      emptyText="Nadie ha registrado tiempo en el periodo."
    />
  )
}

const MAX_EPIC_AXES = 5

function EpicChart({ report }: { report: TimeReport }) {
  const sorted = report.byEpic
    .filter((row) => row.loggedMinutes > 0)
    .sort((a, b) => b.loggedMinutes - a.loggedMinutes)
  const others = sorted.slice(MAX_EPIC_AXES).reduce((sum, row) => sum + row.loggedMinutes, 0)
  const rows = [
    ...sorted.slice(0, MAX_EPIC_AXES).map((row) => ({
      label: row.epic ? `${row.epic.identifier} ${row.epic.title}` : "Sin épica",
      hours: toHours(row.loggedMinutes),
    })),
    ...(others > 0 ? [{ label: "Otros", hours: toHours(others) }] : []),
  ]
  return (
    <RadarBreakdown
      title="Por épica"
      description="Horas registradas en el periodo, una por épica"
      rows={rows}
      totalMinutes={report.totalMinutes}
      emptyText="Ninguna épica tiene horas en el periodo."
    />
  )
}

/**
 * Hours of a project in a period: logged, estimates and how they compare, by week, by person
 * and by epic. The period comes from the page's filters.
 */
export function TimeReport({ projectId, range }: { projectId: string; range: TimeRange }) {
  const report = useTimeReport(projectId, range)

  return (
    <div className="flex flex-col gap-6">
      {report.isError ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar el informe</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(report.error)}
            <Button variant="outline" size="sm" onClick={() => void report.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      ) : report.data && report.data.totalMinutes === 0 && report.data.estimateMinutes === 0 ? (
        <Empty>
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ClockIcon />
            </EmptyMedia>
            <EmptyTitle>Sin horas registradas</EmptyTitle>
            <EmptyDescription>
              Las horas se registran desde la pestaña «Horas» de cada tarea, bug o subtarea, y
              las estimaciones desde su información general.
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : (
        <div
          className={cn("flex flex-col gap-4 transition-opacity", report.isPlaceholderData && "opacity-60")}
          aria-busy={report.isPlaceholderData}
        >
          <KpiCards kpis={report.data && toKpis(report.data)} columns={4} />
          {report.data ? (
            <>
              <WeeksChart report={report.data} />
              <div className="grid items-start gap-4 @5xl/main:grid-cols-2">
                <PeopleChart report={report.data} />
                <EpicChart report={report.data} />
              </div>
            </>
          ) : (
            <Skeleton className="h-72 rounded-xl" />
          )}
        </div>
      )}
    </div>
  )
}
