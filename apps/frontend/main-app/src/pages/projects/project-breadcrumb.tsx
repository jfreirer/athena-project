import { useParams } from "@tanstack/react-router"

import { useProject } from "@/hooks/queries/projects/use-project"

/** Breadcrumb of the project detail: the project's name (shares the page's query). */
export function ProjectBreadcrumb() {
  const { projectId } = useParams({ from: "/_authenticated/projects/$projectId" })
  const project = useProject(projectId)
  return project.data?.name ?? "Proyecto"
}
