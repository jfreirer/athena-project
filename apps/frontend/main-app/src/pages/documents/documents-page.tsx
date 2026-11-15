import { MagnifyingGlassIcon } from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import { usePermissions } from "@/hooks/use-permissions"
import { DocumentsBrowser } from "./documents-browser"

const ORGANIZATION = { scope: "organization" } as const

/**
 * Documents of the organization (policies, handbooks, contracts...), visible to
 * every member and managed by organization admins. Projects and tasks have their own
 * documents in their pages.
 */
export function DocumentsPage() {
  const { can } = usePermissions()
  return (
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <div className="flex flex-col gap-1">
        <h1 className="text-xl font-semibold">Documentación</h1>
        <p className="text-sm text-muted-foreground">
          Documentos de toda la organización. Los de un proyecto o una tarea están en su página.
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          <Button variant="outline" size="sm" nativeButton={false} render={<Link to="/search" />}>
            <MagnifyingGlassIcon data-icon="inline-start" />
            Buscar en documentación
          </Button>
        </div>
      </div>
      <DocumentsBrowser container={ORGANIZATION} canWrite={can("projects:manage")} />
    </div>
  )
}
