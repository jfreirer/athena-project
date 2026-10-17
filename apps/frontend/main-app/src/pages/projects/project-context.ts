import { createContext, useContext } from "react"

import { usePermissions } from "@/hooks/use-permissions"
import type { ProjectPermission } from "@/lib/permissions"
import type { Project } from "@/services/projects/projects.types"

/** Provided by `ProjectGate` to every page of a project. */
export const ProjectContext = createContext<Project | null>(null)

/** The project of the current route (below `ProjectGate`), always loaded. */
export function useCurrentProject() {
  const project = useContext(ProjectContext)
  if (!project) throw new Error("useCurrentProject must be used below ProjectGate")
  return project
}

/** What the current user can do in the current project. */
export function useProjectPermissions() {
  const project = useCurrentProject()
  const { can, canInProject } = usePermissions()
  return {
    can: (permission: ProjectPermission) => canInProject(project.role, permission),
    /** Organization admin (or superadmin): creates/deletes projects, sees all of them. */
    isOrganizationAdmin: can("projects:manage"),
  }
}
