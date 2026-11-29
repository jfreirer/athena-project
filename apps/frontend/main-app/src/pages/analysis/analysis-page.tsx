import { useNavigate, useSearch } from "@tanstack/react-router"
import {
  ClockIcon,
  KanbanIcon,
  ListBulletsIcon,
  TargetIcon,
  TrendUpIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useProjects } from "@/hooks/queries/projects/use-projects"
import { useUrlTab } from "@/hooks/use-url-tab"
import { formatDay } from "@/lib/format"
import { toTimeRange } from "@/lib/time-range"
import { ANALYSIS_TABS, type AnalysisSearch, type AnalysisTab } from "./analysis-state"
import { BacklogPanel } from "./backlog-panel"
import { EstimatesPanel } from "./estimates-panel"
import { FlowPanel } from "./flow-panel"
import { RangeFilter, TimeReport } from "./time-report"

const TABS = [
  { value: "hours", label: "Horas", icon: ClockIcon },
  { value: "flow", label: "Flujo", icon: TrendUpIcon },
  { value: "estimates", label: "Estimaciones", icon: TargetIcon },
  { value: "backlog", label: "Backlog", icon: ListBulletsIcon },
]

/** How the projects are going: hours, flow, estimates and backlog, for one project and period. */
export function AnalysisPage() {
  const search: AnalysisSearch = useSearch({ strict: false })
  const navigate = useNavigate()
  const [tab, setTab] = useUrlTab(ANALYSIS_TABS)
  const projects = useProjects({ page: 1, pageSize: 100, sort: "name", order: "asc" })
  const items = projects.data?.items ?? []
  const selected = items.find((project) => project.id === search.project) ?? items[0]
  const range = toTimeRange(search)
  const invalidRange = !!range.from && !!range.to && range.from > range.to

  const projectPicker = selected ? (
    <Select
      value={selected.id}
      onValueChange={(value) =>
        void navigate({
          to: ".",
          search: (previous: AnalysisSearch) => ({ ...previous, project: value ?? undefined }),
          replace: true,
        })
      }
    >
      <SelectTrigger variant="pill" aria-label="Proyecto" className="w-48">
        <KanbanIcon />
        <SelectValue>{`${selected.key} · ${selected.name}`}</SelectValue>
      </SelectTrigger>
      <SelectContent alignItemWithTrigger={false} align="start" className="w-max min-w-(--anchor-width) max-w-md">
        {items.map((project) => (
          <SelectItem key={project.id} value={project.id}>
            {project.key} · {project.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  ) : null

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader title="Análisis" description="Cómo van los proyectos: horas, flujo, estimaciones y backlog." />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {projectPicker}
          <RangeFilter />
        </div>
        {range.from && range.to && !invalidRange && (
          <span className="text-xs text-muted-foreground">
            Del {formatDay(range.from)} al {formatDay(range.to)}
          </span>
        )}
      </div>

      {projects.isPending ? (
        <Skeleton className="h-72 rounded-xl" />
      ) : !selected ? (
        <Empty>
          <EmptyHeader>
            <EmptyTitle>No hay proyectos que analizar</EmptyTitle>
            <EmptyDescription>Cuando tengas acceso a un proyecto, aparecerá aquí.</EmptyDescription>
          </EmptyHeader>
        </Empty>
      ) : invalidRange ? (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>Periodo no válido</AlertTitle>
          <AlertDescription>La fecha de inicio es posterior a la de fin.</AlertDescription>
        </Alert>
      ) : (
        <Tabs value={tab} onValueChange={(value) => value && setTab(value as AnalysisTab)}>
          <TabsList variant="line" className="w-full justify-start">
            {TABS.map(({ value, label, icon: Icon }) => (
              <TabsTrigger key={value} value={value} className="flex-none">
                <Icon />
                {label}
              </TabsTrigger>
            ))}
          </TabsList>
          <TabsContent value="hours">
            <TimeReport projectId={selected.id} range={range} />
          </TabsContent>
          <TabsContent value="flow">
            <FlowPanel projectId={selected.id} range={range} />
          </TabsContent>
          <TabsContent value="estimates">
            <EstimatesPanel projectId={selected.id} range={range} />
          </TabsContent>
          <TabsContent value="backlog">
            <BacklogPanel projectId={selected.id} range={range} />
          </TabsContent>
        </Tabs>
      )}
    </div>
  )
}
