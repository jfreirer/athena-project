import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import { PROJECT_ROLE_LABELS } from "@/services/projects/projects.mappers"
import type { ProjectRole } from "@/services/projects/projects.types"

/** The project key (ATH), in monospace: it prefixes the identifiers of its tasks. */
export function ProjectKeyBadge({ projectKey, className }: { projectKey: string; className?: string }) {
  return (
    <Badge variant="outline" className={cn("font-mono tracking-wide", className)}>
      {projectKey}
    </Badge>
  )
}

/**
 * Role of a user in a project. `null`: an organization admin that is not a member
 * of the project (it manages it through its organization role).
 */
export function ProjectRoleBadge({ role }: { role: ProjectRole | null }) {
  if (role === null) {
    return (
      <Badge variant="outline" title="Lo gestionas como administrador de la organización">
        Vía organización
      </Badge>
    )
  }
  return (
    <Badge variant={role === "admin" ? "default" : role === "member" ? "secondary" : "outline"}>
      {PROJECT_ROLE_LABELS[role]}
    </Badge>
  )
}
