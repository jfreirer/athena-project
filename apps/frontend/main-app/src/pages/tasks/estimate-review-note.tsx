import { ArrowDownIcon, ArrowUpIcon, CheckIcon, TargetIcon } from "@phosphor-icons/react"

import { useTaskEstimateReview } from "@/hooks/queries/estimate-review/use-estimate-review"
import { formatDuration } from "@/lib/duration"
import type { Task } from "@/services/tasks/tasks.types"

/**
 * Next to the estimate of a finished task: the estimate against the real time of similar
 * finished tasks, with an arrow when it is outside their range. Read only.
 */
export function EstimateReviewNote({ projectId, task }: { projectId: string; task: Task }) {
  const enabled =
    (task.type === "task" || task.type === "bug") &&
    task.status.category === "done" &&
    task.estimateMinutes !== null
  const review = useTaskEstimateReview(projectId, task.id, enabled)
  if (!enabled || !review.data?.reviewable || !review.data.range) return null

  const { range, direction } = review.data
  const similar = `${formatDuration(range.min)} y ${formatDuration(range.max)}`
  return (
    <span className="inline-flex h-5 items-center gap-1 rounded-full bg-ai px-2 text-[0.6875rem] font-medium whitespace-nowrap text-ai-foreground">
      <TargetIcon className="size-3.5 shrink-0" aria-hidden />
      {direction === "above" && <ArrowUpIcon className="size-3.5 shrink-0 text-destructive" aria-label="Por encima" />}
      {direction === "below" && <ArrowDownIcon className="size-3.5 shrink-0 text-destructive" aria-label="Por debajo" />}
      {!direction && <CheckIcon className="size-3.5 shrink-0 text-success" aria-label="Dentro de rango" />}
      {formatDuration(review.data.estimateMinutes ?? 0)} vs. parecidas ({similar})
    </span>
  )
}
