import { Link, useNavigate, useSearch } from "@tanstack/react-router"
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
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"

import { DateRangePicker } from "@/components/date-picker"
import { KpiCards, type Kpi } from "@/components/kpi-cards"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  ChartContainer,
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useTimeReport } from "@/hooks/queries/time/use-time"
import { formatDuration, toHours } from "@/lib/duration"
import { formatDay, formatShare, plural } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import {
  TIME_RANGE_LABELS,
  TIME_RANGE_PRESETS,
  toTimeRange,
  type TimeRangePreset,
  type TimeRangeSearch,
} from "@/lib/time-range"
import { cn } from "@/lib/utils"
import { userDisplayName } from "@/services/tasks/tasks.mappers"
import type { TimeReport } from "@/services/time/time.types"
import { TaskAssigneeAvatar, TaskTypeIcon } from "../tasks/task-badges"
import { TimeProgress } from "../tasks/task-time-tab"
import { useCurrentProject } from "./project-context"

const RANGE_ITEMS = TIME_RANGE_PRESETS.map((preset) => ({
  value: preset,
  label: TIME_RANGE_LABELS[preset],
}))

const weekChartConfig = {
  hours: { label: "Horas", color: "var(--chart-2)" },
} satisfies ChartConfig

const shortDay = new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short" })
/** "6 oct" for a `YYYY-MM-DD` (parsed as a local date). */
function weekLabel(iso: string) {
  const [year, month, day] = iso.split("-").map(Number)
  return shortDay.format(new Date(year, month - 1, day))
}

/** Period selector of the report; it lives in the URL. */
function RangeFilter() {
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

function WeeksChart({ report }: { report: TimeReport }) {
  const data = report.byWeek.map((week) => ({
    week: week.weekStart,
    hours: toHours(week.minutes),
  }))
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Horas por semana</CardTitle>
        <CardDescription>Semanas de lunes a domingo</CardDescription>
      </CardHeader>
      <CardContent>
        {data.length === 0 ? (
          <p className="text-sm text-muted-foreground">Sin horas en el periodo.</p>
        ) : (
          <ChartContainer config={weekChartConfig} className="aspect-auto h-64 w-full">
            <BarChart accessibilityLayer data={data} margin={{ left: -16 }}>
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
                    labelFormatter={(_, payload) =>
                      payload?.[0] ? `Semana del ${weekLabel(String(payload[0].payload.week))}` : ""
                    }
                  />
                }
              />
              <Bar dataKey="hours" fill="var(--color-hours)" radius={4} />
            </BarChart>
          </ChartContainer>
        )}
      </CardContent>
    </Card>
  )
}

function EpicsTable({ projectId, report }: { projectId: string; report: TimeReport }) {
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Por épica</CardTitle>
        <CardDescription>
          Horas del periodo frente a la estimación de sus tareas y bugs
        </CardDescription>
      </CardHeader>
      <CardContent>
        {report.byEpic.length === 0 ? (
          <p className="text-sm text-muted-foreground">El proyecto no tiene épicas.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow className="hover:bg-transparent">
                <TableHead>Épica</TableHead>
                <TableHead className="w-24 text-right">Estimado</TableHead>
                <TableHead className="w-48">Registrado</TableHead>
                <TableHead className="w-24 text-right">Diferencia</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {report.byEpic.map((row) => {
                const difference = row.loggedMinutes - row.estimateMinutes
                return (
                  <TableRow key={row.epic?.id ?? "none"}>
                    <TableCell className="max-w-0">
                      {row.epic ? (
                        <Link
                          to="/projects/$projectId/tasks/$taskNumber"
                          params={{ projectId, taskNumber: String(row.epic.number) }}
                          className="flex min-w-0 items-center gap-1.5 hover:underline"
                        >
                          <TaskTypeIcon type="epic" className="size-3.5" />
                          <span className="font-mono text-muted-foreground">{row.epic.identifier}</span>
                          <span className="truncate">{row.epic.title}</span>
                        </Link>
                      ) : (
                        <span className="text-muted-foreground">Sin épica</span>
                      )}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {row.estimateMinutes ? formatDuration(row.estimateMinutes) : "—"}
                    </TableCell>
                    <TableCell>
                      <TimeProgress
                        logged={row.loggedMinutes}
                        estimate={row.estimateMinutes || null}
                        className="[&>span]:text-xs"
                      />
                    </TableCell>
                    <TableCell
                      className={cn(
                        "text-right tabular-nums",
                        row.estimateMinutes > 0 && difference > 0
                          ? "font-medium text-destructive"
                          : "text-muted-foreground",
                      )}
                    >
                      {row.estimateMinutes
                        ? `${difference > 0 ? "+" : difference < 0 ? "−" : ""}${formatDuration(Math.abs(difference))}`
                        : "—"}
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  )
}

function PeopleTable({ report }: { report: TimeReport }) {
  return (
    <Card variant="flat">
      <CardHeader>
        <CardTitle>Por persona</CardTitle>
        <CardDescription>Quién ha registrado tiempo en el periodo</CardDescription>
      </CardHeader>
      <CardContent>
        {report.byUser.length === 0 ? (
          <p className="text-sm text-muted-foreground">Nadie ha registrado tiempo en el periodo.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {report.byUser.map((row) => {
              const share = report.totalMinutes ? row.minutes / report.totalMinutes : 0
              return (
                <li key={row.user.id} className="flex flex-col gap-1.5">
                  <div className="flex items-center justify-between gap-3 text-xs">
                    <span className="flex min-w-0 items-center gap-2">
                      <TaskAssigneeAvatar assignee={row.user} className="size-5" />
                      <span className="truncate">{userDisplayName(row.user)}</span>
                    </span>
                    <span className="shrink-0 tabular-nums">
                      <span className="font-medium">{formatDuration(row.minutes)}</span>
                      <span className="text-muted-foreground">
                        {" "}
                        · {formatShare(row.minutes, report.totalMinutes)}
                      </span>
                    </span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                    <div className="h-full rounded-full bg-chart-2" style={{ width: `${share * 100}%` }} />
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

/**
 * Time report of the current project: hours logged, estimates and how they compare, by
 * epic, by person and by week, for a period.
 */
export function ProjectTimePage() {
  const project = useCurrentProject()
  const search: TimeRangeSearch = useSearch({ strict: false })
  const range = toTimeRange(search)
  const invalidRange = !!range.from && !!range.to && range.from > range.to
  const report = useTimeReport(project.id, invalidRange ? {} : range)

  return (
    <div className="@container/main flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <RangeFilter />
        {range.from && range.to && !invalidRange && (
          <span className="text-xs text-muted-foreground">
            Del {formatDay(range.from)} al {formatDay(range.to)}
          </span>
        )}
      </div>

      {invalidRange ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>Periodo no válido</AlertTitle>
          <AlertDescription>La fecha de inicio es posterior a la de fin.</AlertDescription>
        </Alert>
      ) : report.isError ? (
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
              <div className="grid items-start gap-4 @5xl/main:grid-cols-[3fr_2fr]">
                <EpicsTable projectId={project.id} report={report.data} />
                <PeopleTable report={report.data} />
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
