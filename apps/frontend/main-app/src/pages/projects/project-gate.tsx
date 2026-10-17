import { useEffect, useRef } from "react"
import { Link, Outlet, useNavigate } from "@tanstack/react-router"
import { KanbanIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { Forbidden } from "@/components/forbidden"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"
import { useProject } from "@/hooks/queries/projects/use-project"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { ProjectContext } from "./project-context"

const isNotFound = (error: unknown) => error instanceof ApiError && error.status === 404

/**
 * Loads the project of `/projects/$projectId/...` once for all its pages and shows
 * the "not found / no access" states. Visible to its members and organization admins.
 */
export function ProjectGate({ projectId }: { projectId: string }) {
  const navigate = useNavigate()
  const project = useProject(projectId)

  // A project belongs to one organization: switching to another one goes back to the list
  const activeOrganizationId = useActiveOrganizationId()
  const openedIn = useRef(activeOrganizationId)
  useEffect(() => {
    if (activeOrganizationId !== openedIn.current) void navigate({ to: "/projects" })
  }, [activeOrganizationId, navigate])

  if (project.isPending) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        <Skeleton className="h-7 w-48" />
        <Skeleton className="h-4 w-80" />
        <Skeleton className="h-48 w-full rounded-xl" />
      </div>
    )
  }

  if (project.isError) {
    return (
      <div className="flex flex-1 flex-col gap-4 p-4 pt-0">
        {isForbidden(project.error) ? (
          <Forbidden />
        ) : isNotFound(project.error) ? (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <KanbanIcon />
              </EmptyMedia>
              <EmptyTitle>Proyecto no encontrado</EmptyTitle>
              <EmptyDescription>
                Puede que se haya eliminado, que pertenezca a otra organización o que no
                participes en él.
              </EmptyDescription>
            </EmptyHeader>
            <EmptyContent>
              <Button variant="outline" nativeButton={false} render={<Link to="/projects" />}>
                Volver a proyectos
              </Button>
            </EmptyContent>
          </Empty>
        ) : (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo cargar el proyecto</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(project.error)}
              <Button variant="outline" size="sm" onClick={() => void project.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )}
      </div>
    )
  }

  return (
    <ProjectContext.Provider value={project.data}>
      <Outlet />
    </ProjectContext.Provider>
  )
}
