import { Link } from "@tanstack/react-router"
import { WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { useProjectEstimateReview } from "@/hooks/queries/estimate-review/use-estimate-review"
import { formatDuration } from "@/lib/duration"
import { getEstimateReviewErrorMessage } from "@/services/estimate-review/estimate-review.service"
import type { FlaggedTask } from "@/services/estimate-review/estimate-review.types"
import { useCurrentProject } from "./project-context"

const DIRECTION_LABELS = { below: "Por debajo", above: "Por encima" } as const

function FlaggedRow({ task }: { task: FlaggedTask }) {
  const { min, max } = task.range
  return (
    <li className="flex flex-col gap-1 py-3">
      <div className="flex min-w-0 items-center justify-between gap-2">
        <Link
          to="/projects/$projectId/tasks/$taskNumber"
          params={{ projectId: task.projectId, taskNumber: String(task.number) }}
          target="_blank"
          className="min-w-0 truncate text-xs font-medium hover:underline"
        >
          <span className="font-mono text-muted-foreground">{task.key}</span> {task.title}
        </Link>
        <Badge variant="outline" className="h-4 shrink-0 text-[0.625rem]">
          {DIRECTION_LABELS[task.direction]}
        </Badge>
      </div>
      <span className="text-[0.6875rem] text-muted-foreground tabular-nums">
        Estimada {formatDuration(task.estimateMinutes)} · real {formatDuration(task.actualMinutes)} ·
        parecidas terminadas entre {formatDuration(min)} y {formatDuration(max)}
      </span>
    </li>
  )
}

/** Finished tasks whose estimate falls outside the real time of their similar finished tasks. */
export function ProjectEstimatesPage() {
  const project = useCurrentProject()
  const review = useProjectEstimateReview(project.id)

  if (review.isPending) {
    return (
      <div className="flex flex-col gap-3">
        {Array.from({ length: 4 }, (_, index) => (
          <Skeleton key={index} className="h-10 w-full" />
        ))}
      </div>
    )
  }
  if (review.isError) {
    return (
      <Alert variant="destructive">
        <WarningCircleIcon />
        <AlertTitle>No se pudo revisar las estimaciones</AlertTitle>
        <AlertDescription>{getEstimateReviewErrorMessage(review.error)}</AlertDescription>
      </Alert>
    )
  }

  const { checked, flagged } = review.data
  return (
    <div className="flex flex-col gap-3">
      <p className="text-xs text-muted-foreground">
        Tareas terminadas cuya estimación queda fuera de lo que costaron tareas parecidas, de la más
        alejada a la menos. Revisadas: {checked}.
      </p>
      {flagged.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          Ninguna tarea terminada se aleja de lo que costaron tareas parecidas.
        </p>
      ) : (
        <ul className="flex flex-col divide-y">
          {flagged.map((task) => (
            <FlaggedRow key={task.taskId} task={task} />
          ))}
        </ul>
      )}
    </div>
  )
}
