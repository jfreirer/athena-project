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
import { useAssigneeSuggestion } from "@/hooks/queries/assignees/use-assignee-suggestion"
import { getAssigneeErrorMessage } from "@/services/assignees/assignees.service"
import type { AssigneeSuggestionInput } from "@/services/assignees/assignees.types"

interface AssigneeSuggestionButtonProps {
  projectId: string
  /** The draft at the moment of asking; null while it has no title. */
  getDraft: () => AssigneeSuggestionInput | null
  /** Called with the user id of the person chosen. */
  onUse: (userId: string) => void
  disabled?: boolean
}

/**
 * "Sugerir": who finished similar tasks. Only a suggestion: the field changes when the
 * user presses "Usar".
 */
export function AssigneeSuggestionButton({
  projectId,
  getDraft,
  onUse,
  disabled,
}: AssigneeSuggestionButtonProps) {
  const [open, setOpen] = useState(false)
  const [missingTitle, setMissingTitle] = useState(false)
  const suggestion = useAssigneeSuggestion(projectId)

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

  const candidates = suggestion.data?.candidates ?? []
  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger
        render={
          <Button
            type="button"
            variant="outline"
            className={aiButtonClassName(!disabled)}
            disabled={disabled}
            aria-label="Sugerir responsable a partir de tareas parecidas"
          />
        }
      >
        <SparkleIcon data-icon="inline-start" />
        Sugerir
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80">
        <PopoverHeader>
          <PopoverTitle>Responsable sugerido</PopoverTitle>
          <PopoverDescription>
            Quién terminó tareas parecidas. Solo es una sugerencia.
          </PopoverDescription>
        </PopoverHeader>

        {missingTitle ? (
          <p className="text-muted-foreground">Escribe primero un título.</p>
        ) : suggestion.isPending ? (
          <div className="flex items-center gap-2 text-muted-foreground">
            <Spinner /> Buscando tareas parecidas…
          </div>
        ) : suggestion.isError ? (
          <p className="text-destructive">{getAssigneeErrorMessage(suggestion.error)}</p>
        ) : suggestion.data ? (
          candidates.length === 0 ? (
            <p className="text-muted-foreground">
              Todavía nadie ha terminado una tarea parecida en el proyecto.
            </p>
          ) : (
            <ul className="flex flex-col gap-2">
              {candidates.map((candidate) => (
                <li key={candidate.userId} className="flex items-center justify-between gap-2">
                  <div className="flex min-w-0 flex-col">
                    <span className="truncate font-medium">{candidate.name}</span>
                    <span className="text-muted-foreground">
                      {candidate.similarTasks === 1
                        ? "1 tarea parecida"
                        : `${candidate.similarTasks} tareas parecidas`}
                      {" · "}
                      {candidate.references.map((reference, index) => (
                        <span key={reference.taskId}>
                          {index > 0 && ", "}
                          <Link
                            to="/projects/$projectId/tasks/$taskNumber"
                            params={{
                              projectId: reference.projectId,
                              taskNumber: String(Number(reference.key.split("-").pop())),
                            }}
                            target="_blank"
                            className="font-mono hover:underline"
                            title={reference.title}
                          >
                            {reference.key}
                          </Link>
                        </span>
                      ))}
                    </span>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => {
                      onUse(candidate.userId)
                      setOpen(false)
                    }}
                  >
                    Usar
                  </Button>
                </li>
              ))}
            </ul>
          )
        ) : null}
      </PopoverContent>
    </Popover>
  )
}
