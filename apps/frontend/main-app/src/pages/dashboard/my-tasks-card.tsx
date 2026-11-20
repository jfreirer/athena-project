import { useState } from "react"
import { CheckCircleIcon } from "@phosphor-icons/react"

import { TabCount } from "@/components/tab-count"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useHomeSummary, useHomeTasks } from "@/hooks/queries/home/use-home"
import { usePermissions } from "@/hooks/use-permissions"
import { formatNumber } from "@/lib/format"
import type { StatusCategory } from "@/services/workflows/workflows.types"
import { TaskRow } from "../tasks/task-row"
import { CardEmpty, CardError, RowsSkeleton } from "./card-states"

type Tab = "open" | "in_progress" | "todo"

const TABS: { value: Tab; label: string; categories: StatusCategory[] }[] = [
  { value: "open", label: "Pendientes", categories: ["todo", "in_progress"] },
  { value: "in_progress", label: "En curso", categories: ["in_progress"] },
  { value: "todo", label: "Por hacer", categories: ["todo"] },
]

const PAGE_SIZE = 8

/** Tasks assigned to the user in every project, closest due date first. */
export function MyTasksCard() {
  const [tab, setTab] = useState<Tab>("open")
  const [pageSize, setPageSize] = useState(PAGE_SIZE)
  const { canInProject } = usePermissions()
  const categories = TABS.find((item) => item.value === tab)!.categories
  const tasks = useHomeTasks({ page: 1, pageSize, statusCategories: categories })
  const summary = useHomeSummary()
  const counts: Record<Tab, number | undefined> = {
    open: summary.data?.openTasks,
    in_progress: summary.data?.inProgressTasks,
    todo: summary.data && summary.data.openTasks - summary.data.inProgressTasks,
  }

  const changeTab = (value: Tab) => {
    setTab(value)
    setPageSize(PAGE_SIZE)
  }

  return (
    <Card variant="flat" className="min-w-0">
      <CardHeader>
        <CardTitle className="text-base">Mis tareas</CardTitle>
        <CardDescription>Asignadas a ti en todos tus proyectos, por fecha límite.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <Tabs value={tab} onValueChange={(value) => changeTab(value as Tab)}>
          <TabsList variant="line" className="w-full justify-start">
            {TABS.map((item) => (
              <TabsTrigger key={item.value} value={item.value} className="flex-none">
                {item.label}
                <TabCount value={counts[item.value]} />
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>

        {tasks.isPending ? (
          <RowsSkeleton rows={5} />
        ) : tasks.isError ? (
          <CardError
            title="No se pudieron cargar tus tareas"
            error={tasks.error}
            onRetry={() => void tasks.refetch()}
          />
        ) : tasks.data.items.length === 0 ? (
          <CardEmpty icon={CheckCircleIcon} title="Nada por aquí">
            No tienes tareas {tab === "open" ? "pendientes" : "en este estado"}.
          </CardEmpty>
        ) : (
          <ul className="divide-y divide-border/50">
            {tasks.data.items.map((task) => (
              <TaskRow
                key={task.id}
                projectId={task.project.id}
                projectName={task.project.name}
                showAssignee={false}
                task={task}
                editable={canInProject(task.projectRole, "tasks:write")}
              />
            ))}
          </ul>
        )}
      </CardContent>
      {tasks.data && tasks.data.total > tasks.data.items.length && (
        <CardFooter className="justify-between text-muted-foreground">
          <span>
            Mostrando {formatNumber(tasks.data.items.length)} de {formatNumber(tasks.data.total)}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={tasks.isPlaceholderData || pageSize >= 100}
            onClick={() => setPageSize((size) => Math.min(size + PAGE_SIZE, 100))}
          >
            Ver más
          </Button>
        </CardFooter>
      )}
    </Card>
  )
}
