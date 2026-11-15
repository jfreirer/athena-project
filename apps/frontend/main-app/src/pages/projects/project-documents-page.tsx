import { MagnifyingGlassIcon } from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import { DocumentsBrowser } from "../documents/documents-browser"
import { useCurrentProject, useProjectPermissions } from "./project-context"

/** Documents of the current project (its tasks have their own, in their page). */
export function ProjectDocumentsPage() {
  const project = useCurrentProject()
  const { can } = useProjectPermissions()
  return (
    <div className="flex max-w-5xl flex-col gap-4">
      <div className="flex flex-col gap-2">
        <p className="text-sm text-muted-foreground">
          Especificaciones, actas y demás documentos del proyecto. Los ven todos sus miembros.
        </p>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" nativeButton={false} render={<Link to="/search" />}>
            <MagnifyingGlassIcon data-icon="inline-start" />
            Buscar contexto del proyecto
          </Button>
        </div>
      </div>
      <DocumentsBrowser
        container={{ scope: "project", projectId: project.id }}
        canWrite={can("tasks:write")}
      />
    </div>
  )
}
