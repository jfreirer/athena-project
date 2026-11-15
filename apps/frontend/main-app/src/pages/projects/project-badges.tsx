import { Badge } from "@/components/ui/badge"
import { usePermissions } from "@/hooks/use-permissions"
import { cn } from "@/lib/utils"
import { PROJECT_ROLE_LABELS } from "@/services/projects/projects.mappers"
import type { ProjectRole } from "@/services/projects/projects.types"

/** The project key (ATH), in monospace: it prefixes the identifiers of its tasks. */
export function ProjectKeyBadge({ projectKey, className }: { projectKey: string; className?: string }) {
  return (
    <Badge variant="secondary" className={cn("font-mono tracking-wide", className)}>
      {projectKey}
    </Badge>
  )
}

/**
 * Role of a user in a project. `null`: not a member of the project. An organization admin
 * manages it through its organization role; a Project Manager only sees it (as a viewer).
 */
export function ProjectRoleBadge({ role }: { role: ProjectRole | null }) {
  const { can } = usePermissions()
  if (role === null) {
    return can("projects:manage") ? (
      <Badge variant="secondary" title="Lo gestionas como administrador de la organización">
        Vía organización
      </Badge>
    ) : (
      <Badge variant="outline" title="No participas en este proyecto: solo puedes consultarlo">
        Solo lectura
      </Badge>
    )
  }
  return (
    <Badge variant={role === "admin" ? "default" : role === "member" ? "secondary" : "outline"}>
      {PROJECT_ROLE_LABELS[role]}
    </Badge>
  )
}
