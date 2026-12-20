import { useState } from "react"
import { SparkleIcon } from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { Button } from "@/components/ui/button"
import {
  Popover,
  PopoverContent,
  PopoverDescription,
  PopoverHeader,
  PopoverTitle,
  PopoverTrigger,
} from "@/components/ui/popover"
import { Spinner } from "@/components/ui/spinner"
import { aiButtonClassName } from "@/lib/ai-button"
import { useEstimateSuggestion } from "@/hooks/queries/estimates/use-estimate-suggestion"
import { formatDuration } from "@/lib/duration"
import { getEstimateErrorMessage } from "@/services/estimates/estimates.service"
import type {
  EstimateConfidence,
  EstimateSuggestionInput,
} from "@/services/estimates/estimates.types"

const CONFIDENCE_LABELS: Record<EstimateConfidence, string> = {
  high: "Confianza alta",
  medium: "Confianza media",
  low: "Confianza baja",
}

interface EstimateSuggestionButtonProps {
  projectId: string
  /** The draft at the moment of asking; null while it has no title. */
  getDraft: () => EstimateSuggestionInput | null
  /** Called with the suggested minutes when the user chooses to use them. */
  onUse: (minutes: number) => void
  disabled?: boolean
}

/**
 * "Sugerir": estimate from similar finished tasks and the time they really took.
 * Only a suggestion: the field changes when the user presses "Usar".
 */
export function EstimateSuggestionButton({
  projectId,
  getDraft,
  onUse,
  disabled,
}: EstimateSuggestionButtonProps) {
  const [open, setOpen] = useState(false)
  const [missingTitle, setMissingTitle] = useState(false)
  const suggestion = useEstimateSuggestion(projectId)

  const onOpenChange = (next: boolean) => {
    setOpen(next)
    if (!next) return
    const draft = getDraft()
    setMissingTitle(draft === null)
    if (draft === null) {
      suggestion.reset()
      return
    }
    suggestion.mutate(draft)
  }

  const data = suggestion.data
  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger
        render={
          <Button
            type="button"
            variant="outline"
            className={aiButtonClassName(!disabled)}
            disabled={disabled}
            aria-label="Sugerir una estimación a partir de tareas parecidas"
          />
        }
      >
        <SparkleIcon data-icon="inline-start" />
        Sugerir
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80">
        <PopoverHeader>
          <PopoverTitle>Estimación sugerida</PopoverTitle>
          <PopoverDescription>
            A partir de tareas parecidas ya terminadas y del tiempo que costaron.
          </PopoverDescription>
        </PopoverHeader>

        {missingTitle ? (
          <p className="text-muted-foreground">Escribe primero un título.</p>
        ) : suggestion.isPending ? (
          <div className="flex items-center gap-2 text-muted-foreground">
            <Spinner /> Buscando tareas parecidas…
          </div>
        ) : suggestion.isError ? (
          <p className="text-destructive">{getEstimateErrorMessage(suggestion.error)}</p>
        ) : data ? (
          <>
            {data.suggestedMinutes !== null ? (
              <div className="flex items-end justify-between gap-2">
                <div>
                  <p className="text-2xl font-semibold tabular-nums">
                    {formatDuration(data.suggestedMinutes)}
                  </p>
                  {data.range && (
                    <p className="text-muted-foreground">
                      Entre {formatDuration(data.range.min)} y {formatDuration(data.range.max)}
                      {data.confidence && ` · ${CONFIDENCE_LABELS[data.confidence]}`}
                    </p>
                  )}
                </div>
                <Button
                  type="button"
                  onClick={() => {
                    onUse(data.suggestedMinutes!)
                    setOpen(false)
                  }}
                >
                  Usar
                </Button>
              </div>
            ) : (
              <p className="text-muted-foreground">
                No hay suficientes tareas parecidas terminadas con horas registradas para sugerir
                una estimación.
              </p>
            )}

            {data.references.length > 0 && (
              <div className="flex flex-col gap-1">
                <p className="font-medium">Basada en</p>
                <ul className="flex flex-col gap-1">
                  {data.references.map((reference) => (
                    <li key={reference.taskId} className="flex items-baseline justify-between gap-2">
                      <Link
                        to="/projects/$projectId/tasks/$taskNumber"
                        params={{
                          projectId: reference.projectId,
                          taskNumber: String(reference.number),
                        }}
                        target="_blank"
                        className="min-w-0 truncate hover:underline"
                        title={`${reference.key} · ${reference.title} (${reference.projectName})`}
                      >
                        <span className="font-mono text-muted-foreground">{reference.key}</span>{" "}
                        {reference.title}
                      </Link>
                      <span className="shrink-0 text-muted-foreground tabular-nums">
                        {reference.estimateMinutes !== null &&
                          `${formatDuration(reference.estimateMinutes)} → `}
                        {formatDuration(reference.actualMinutes)}
                      </span>
                    </li>
                  ))}
                </ul>
                <p className="text-muted-foreground">Estimado → real</p>
              </div>
            )}
          </>
        ) : null}
      </PopoverContent>
    </Popover>
  )
}
