import type { Task } from "@/services/tasks/tasks.types"
import type { Workflow } from "@/services/workflows/workflows.types"

/**
 * Moving ``task`` to ``statusId`` closes a bug (it goes to a finished status from an
 * unfinished one): ask how it was resolved before saving (``BugResolutionDialog``).
 */
export function closesBug(task: Task, statusId: string, workflow: Workflow | undefined) {
  if (!task.bug || task.status.category === "done") return false
  return workflow?.statuses.find((status) => status.id === statusId)?.category === "done"
}
