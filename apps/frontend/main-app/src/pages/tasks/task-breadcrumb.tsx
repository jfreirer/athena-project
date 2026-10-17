import { useParams } from "@tanstack/react-router"

import { useTask } from "@/hooks/queries/tasks/use-task"
import { parseTaskNumber } from "@/services/tasks/tasks.mappers"

/** Breadcrumb of the task detail: its identifier, e.g. ATH-12 (shares the page's query). */
export function TaskBreadcrumb() {
  const { projectId, taskNumber } = useParams({
    from: "/_authenticated/projects/$projectId/tasks/$taskNumber",
  })
  const number = parseTaskNumber(taskNumber)
  const task = useTask(projectId, number ?? 0, { enabled: number !== null })
  return task.data?.identifier ?? "Tarea"
}
