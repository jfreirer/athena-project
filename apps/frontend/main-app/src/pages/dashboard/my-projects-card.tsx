import { Link } from "@tanstack/react-router"
import { KanbanIcon, UsersIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { useHomeProjects } from "@/hooks/queries/home/use-home"
import { formatShare, plural } from "@/lib/format"
import type { HomeProject } from "@/services/home/home.types"
import { ProjectKeyBadge, ProjectRoleBadge } from "../projects/project-badges"
import { CardEmpty, CardError } from "./card-states"

const SHOWN = 6

function ProjectTile({ project }: { project: HomeProject }) {
  const percent = project.totalTasks ? Math.round((project.doneTasks / project.totalTasks) * 100) : 0
  return (
    <Link
      to="/projects/$projectId"
      params={{ projectId: project.id }}
      className="flex flex-col gap-3 rounded-2xl border p-3 transition-colors hover:bg-muted/40"
    >
      <div className="flex items-center gap-2">
        <ProjectKeyBadge projectKey={project.key} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{project.name}</span>
        <ProjectRoleBadge role={project.role} />
      </div>
      <div className="flex flex-col gap-1.5">
        <div
          className="h-1.5 overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={project.totalTasks}
          aria-valuenow={project.doneTasks}
          aria-label={`${project.doneTasks} de ${project.totalTasks} tareas hechas`}
        >
          <div className="h-full rounded-full bg-success transition-[width] duration-500 ease-out" style={{ width: `${percent}%` }} />
        </div>
        <div className="flex justify-between text-muted-foreground">
          <span>
            {project.totalTasks
              ? `${formatShare(project.doneTasks, project.totalTasks)} completado`
              : "Sin tareas todavía"}
          </span>
          <span>
            {project.doneTasks}/{project.totalTasks}
          </span>
        </div>
      </div>
      <div className="flex items-center justify-between text-muted-foreground">
        <span className={project.myOpenTasks ? "font-medium text-foreground" : undefined}>
          {project.myOpenTasks
            ? plural(project.myOpenTasks, "tarea tuya abierta", "tareas tuyas abiertas")
            : "Nada abierto para ti"}
        </span>
        <span className="inline-flex items-center gap-1">
          <UsersIcon className="size-3.5" aria-hidden />
          {project.memberCount}
        </span>
      </div>
    </Link>
  )
}

/** The projects the user takes part in, with their progress. */
export function MyProjectsCard() {
  const projects = useHomeProjects({ page: 1, pageSize: SHOWN })

  return (
    <Card variant="flat" className="min-w-0">
      <CardHeader>
        <CardTitle className="text-base">Mis proyectos</CardTitle>
        <CardDescription>Donde tienes más trabajo pendiente, primero.</CardDescription>
        <CardAction>
          <Button variant="ghost" size="sm" render={<Link to="/projects" />}>
            Ver todos
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent>
        {projects.isPending ? (
          <div className="grid gap-3 @3xl/main:grid-cols-2" aria-hidden>
            {Array.from({ length: 4 }, (_, index) => (
              <Skeleton key={index} className="h-28 rounded-2xl" />
            ))}
          </div>
        ) : projects.isError ? (
          <CardError
            title="No se pudieron cargar tus proyectos"
            error={projects.error}
            onRetry={() => void projects.refetch()}
          />
        ) : projects.data.items.length === 0 ? (
          <CardEmpty icon={KanbanIcon} title="Todavía no participas en ningún proyecto">
            Cuando te añadan a uno, aparecerá aquí.
          </CardEmpty>
        ) : (
          <div className="grid gap-3 @3xl/main:grid-cols-2">
            {projects.data.items.map((project) => (
              <ProjectTile key={project.id} project={project} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
