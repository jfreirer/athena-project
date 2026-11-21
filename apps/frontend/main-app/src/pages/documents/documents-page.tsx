import { MagnifyingGlassIcon } from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { PageHeader } from "@/components/page-header"
import { Button } from "@/components/ui/button"
import { usePermissions } from "@/hooks/use-permissions"
import { DocumentsBrowser } from "./documents-browser"
import { useUrlBrowserState } from "./documents-state"

/** What is uploaded or created without choosing a place belongs to the organization. */
const ORGANIZATION = { scope: "organization" } as const

/**
 * Documents of the organization, of its projects and of its tasks (what the user can see),
 * in one tree. The organization's are managed by its admins; those of a project, by the
 * people who work on it. Where the user is (node, search, page...) is in the URL.
 */
export function DocumentsPage() {
  const { can } = usePermissions()
  const [state, onStateChange] = useUrlBrowserState()
  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader
        title="Documentación"
        description="Documentos de la organización, de sus proyectos y de sus tareas."
        actions={
          <Button variant="outline" size="sm" nativeButton={false} render={<Link to="/search" />}>
            <MagnifyingGlassIcon data-icon="inline-start" />
            Buscar en documentación
          </Button>
        }
      />
      <DocumentsBrowser
        container={ORGANIZATION}
        canWrite={can("projects:manage")}
        everyLevel
        state={state}
        onStateChange={onStateChange}
      />
    </div>
  )
}
