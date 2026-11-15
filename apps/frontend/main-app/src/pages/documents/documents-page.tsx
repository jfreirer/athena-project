import { MagnifyingGlassIcon } from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { PageHeader } from "@/components/page-header"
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
      <PageHeader
        title="Documentación"
        description="Documentos de toda la organización. Los de un proyecto o una tarea están en su página."
        actions={
          <Button variant="outline" size="sm" nativeButton={false} render={<Link to="/search" />}>
            <MagnifyingGlassIcon data-icon="inline-start" />
            Buscar en documentación
          </Button>
        }
      />
      <DocumentsBrowser container={ORGANIZATION} canWrite={can("projects:manage")} />
    </div>
  )
}
