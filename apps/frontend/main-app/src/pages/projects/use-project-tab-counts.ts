import { useProjectEstimateReview } from "@/hooks/queries/estimate-review/use-estimate-review"
import { useDocumentCount } from "@/hooks/queries/documents/use-documents"
import { useProjectComments } from "@/hooks/queries/comments/use-comments"
import { useProjectMembers } from "@/hooks/queries/projects/use-project-members"
import { useTasks } from "@/hooks/queries/tasks/use-tasks"

/** The backlog lists epics, tasks and bugs (subtasks hang from them); the board, tasks and bugs. */
const BACKLOG_TYPES = ["epic", "task", "bug"] as const
const BOARD_TYPES = ["task", "bug"] as const

/**
 * How many elements each tab of a project holds (the counters next to their labels), by tab.
 * Tabs that do not list elements (the workflow's configuration, the time report of a period)
 * have none. Each one reuses the query its page makes, or a one-item page for the total.
 */
export function useProjectTabCounts(projectId: string) {
  const backlog = useTasks(projectId, { page: 1, pageSize: 1, types: [...BACKLOG_TYPES] })
  const board = useTasks(projectId, { page: 1, pageSize: 1, types: [...BOARD_TYPES] })
  const members = useProjectMembers(projectId)
  const comments = useProjectComments(projectId)
  const documents = useDocumentCount({ scope: "project", projectId })
  // The estimates tab lists the flagged tasks
  const estimates = useProjectEstimateReview(projectId)

  return {
    backlog: backlog.data?.total,
    board: board.data?.total,
    members: members.data?.length,
    comments: comments.data?.pages[0]?.total,
    documents: documents.data,
    estimates: estimates.data?.flagged.length,
  } as const
}
