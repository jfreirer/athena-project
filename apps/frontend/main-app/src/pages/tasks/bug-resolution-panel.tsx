import { useState } from "react"
import {
  ArrowClockwiseIcon,
  SparkleIcon,
  ThumbsDownIcon,
  ThumbsUpIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { Link } from "@tanstack/react-router"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { SimilarityBar } from "@/components/similarity-bar"
import {
  useRateSuggestion,
  useRequestSuggestion,
  useResolutionSuggestions,
} from "@/hooks/queries/bug-resolution/use-bug-resolution"
import { aiButtonClassName } from "@/lib/ai-button"
import { formatDay, formatRelative } from "@/lib/format"
import { getBugResolutionErrorMessage } from "@/services/bug-resolution/bug-resolution.service"
import {
  isInProgress,
  type Proposal,
  type ProposalConfidence,
  type SimilarBug,
  type Suggestion,
  type SuggestionStage,
} from "@/services/bug-resolution/bug-resolution.types"
import type { Task } from "@/services/tasks/tasks.types"

const STAGE_LABELS: Record<SuggestionStage | "pending", string> = {
  pending: "En cola…",
  searching: "Buscando bugs parecidos…",
  reading: "Leyendo cómo se resolvieron…",
  drafting: "Redactando propuestas…",
}

/** How close the bugs a proposal is based on are to this one (the best of them). */
function referenceSimilarity(suggestion: Suggestion, proposal: Proposal): number | null {
  const similarities = suggestion.similarBugs
    .filter((bug) => proposal.referenceKeys.includes(bug.key))
    .map((bug) => bug.similarity)
  return similarities.length > 0 ? Math.max(...similarities) : null
}

const CONFIDENCE_LABELS: Record<ProposalConfidence, string> = {
  high: "Confianza alta",
  medium: "Confianza media",
  low: "Confianza baja",
}

function BugLink({ bug }: { bug: Pick<SimilarBug, "key" | "title" | "projectId" | "number"> }) {
  return (
    <Link
      to="/projects/$projectId/tasks/$taskNumber"
      params={{ projectId: bug.projectId, taskNumber: String(bug.number) }}
      className="hover:underline"
    >
      <span className="font-mono text-muted-foreground">{bug.key}</span> {bug.title}
    </Link>
  )
}

function SimilarBugs({ bugs }: { bugs: SimilarBug[] }) {
  return (
    <div className="flex flex-col gap-2">
      <h3 className="text-xs text-muted-foreground">Bugs parecidos resueltos</h3>
      <ul className="flex flex-col divide-y">
        {bugs.map((bug) => (
          <li key={bug.taskId} className="flex flex-col gap-1 p-3 text-sm">
            <div className="flex items-baseline justify-between gap-2">
              <BugLink bug={bug} />
              <SimilarityBar value={bug.similarity} />
            </div>
            {bug.resolution ? (
              <p className="text-xs text-muted-foreground">
                {bug.resolutionSummary ?? bug.rootCause ?? "Corregido"}
                {bug.fixedInVersion && ` · corregido en ${bug.fixedInVersion}`}
                {bug.closedAt && ` · ${formatDay(bug.closedAt.slice(0, 10))}`}
              </p>
            ) : (
              <p className="text-xs text-muted-foreground italic">Resolución no documentada</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

function SuggestionResult({
  suggestion,
  onRate,
  rating,
}: {
  suggestion: Suggestion
  onRate: (rating: "useful" | "not_useful") => void
  rating: boolean
}) {
  const byKey = new Map(suggestion.similarBugs.map((bug) => [bug.key, bug]))

  if (isInProgress(suggestion)) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner />
        {STAGE_LABELS[suggestion.stage ?? "pending"]}
      </div>
    )
  }
  if (suggestion.status === "no_references") {
    return (
      <p className="text-sm text-muted-foreground">
        No hay bugs parecidos resueltos todavía. Cuando se cierren bugs similares documentando
        cómo se resolvieron, podrán usarse como referencia.
      </p>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      {suggestion.status === "failed" && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudieron generar propuestas</AlertTitle>
          <AlertDescription>
            Inténtalo de nuevo más tarde.
            {suggestion.similarBugs.length > 0 && " Mientras, puedes revisar los bugs parecidos."}
          </AlertDescription>
        </Alert>
      )}
      {suggestion.proposals.length > 0 && (
        <>
          <ol className="flex flex-col gap-3">
            {suggestion.proposals.map((proposal, index) => (
              <li key={index} className="flex flex-col gap-1.5 rounded-2xl border p-3 text-xs">
                <div className="flex items-center justify-end gap-2">
                  <Badge variant="secondary">{CONFIDENCE_LABELS[proposal.confidence]}</Badge>
                  {referenceSimilarity(suggestion, proposal) !== null && (
                    <SimilarityBar value={referenceSimilarity(suggestion, proposal) ?? 0} />
                  )}
                </div>
                <h3 className="text-xs font-medium">{proposal.title}</h3>
                <p className="text-xs">
                  <span className="text-muted-foreground">Causa probable: </span>
                  {proposal.probableCause}
                </p>
                <ol className="ml-4 list-decimal text-xs">
                  {proposal.steps.map((step, stepIndex) => (
                    <li key={stepIndex}>{step}</li>
                  ))}
                </ol>
                <p className="flex flex-wrap gap-x-3 gap-y-1 text-xs">
                  <span className="text-muted-foreground">Basada en:</span>
                  {proposal.referenceKeys.map((key) => {
                    const bug = byKey.get(key)
                    return bug ? <BugLink key={key} bug={bug} /> : <span key={key}>{key}</span>
                  })}
                </p>
              </li>
            ))}
          </ol>
          <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            ¿Te han servido?
            <Button
              size="sm"
              variant={suggestion.myRating === "useful" ? "secondary" : "ghost"}
              disabled={rating}
              aria-pressed={suggestion.myRating === "useful"}
              onClick={() => onRate("useful")}
            >
              <ThumbsUpIcon data-icon="inline-start" />
              Útil
            </Button>
            <Button
              size="sm"
              variant={suggestion.myRating === "not_useful" ? "secondary" : "ghost"}
              disabled={rating}
              aria-pressed={suggestion.myRating === "not_useful"}
              onClick={() => onRate("not_useful")}
            >
              <ThumbsDownIcon data-icon="inline-start" />
              No útil
            </Button>
          </div>
        </>
      )}
      {suggestion.similarBugs.length > 0 && <SimilarBugs bugs={suggestion.similarBugs} />}
    </div>
  )
}

/**
 * Resolution proposals of a bug, from similar resolved bugs (rag-api). Never written
 * to the bug: they are only shown here, with their history and the user's rating.
 */
export function BugResolutionPanel({
  projectId,
  task,
  canRequest,
}: {
  projectId: string
  task: Task
  canRequest: boolean
}) {
  const suggestions = useResolutionSuggestions(projectId, task.number)
  const request = useRequestSuggestion(projectId, task.number)
  const rate = useRateSuggestion(projectId, task.number)
  const [shown, setShown] = useState<string | null>(null)

  const list = suggestions.data ?? []
  const current = list.find((item) => item.id === shown) ?? list[0]
  const resolved = task.status.category === "done"
  const busy = request.isPending || (current !== undefined && isInProgress(current))

  return (
    <section className="flex flex-col gap-4" aria-labelledby="bug-resolution-title">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex flex-col gap-1">
          <h2 id="bug-resolution-title" className="text-sm font-medium">
            Propuestas de resolución
          </h2>
          <p className="text-xs text-muted-foreground">
            Generadas con IA a partir de bugs anteriores. Revísalas antes de aplicarlas.
          </p>
        </div>
        {canRequest && !resolved && (
          <Button
            variant="outline"
            className={aiButtonClassName(!busy)}
            disabled={busy}
            onClick={() => {
              setShown(null)
              request.mutate(current !== undefined)
            }}
          >
            {request.isPending ? (
              <Spinner data-icon="inline-start" />
            ) : current ? (
              <ArrowClockwiseIcon data-icon="inline-start" />
            ) : (
              <SparkleIcon data-icon="inline-start" />
            )}
            {current ? "Regenerar" : "Proponer resolución"}
          </Button>
        )}
      </div>

      {request.isError && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertDescription>{getBugResolutionErrorMessage(request.error)}</AlertDescription>
        </Alert>
      )}

      {suggestions.isPending ? (
        <Skeleton className="h-24 w-full" />
      ) : suggestions.isError ? (
        <p className="text-sm text-muted-foreground">
          {getBugResolutionErrorMessage(suggestions.error)}
        </p>
      ) : current ? (
        <>
          <SuggestionResult
            suggestion={current}
            rating={rate.isPending}
            onRate={(value) => rate.mutate({ id: current.id, rating: value })}
          />
          {list.length > 1 && (
            <div className="flex flex-col gap-1">
              <h3 className="text-xs text-muted-foreground">Propuestas anteriores</h3>
              <ul className="flex flex-wrap gap-2">
                {list.map((item) => (
                  <li key={item.id}>
                    <Button
                      size="sm"
                      variant={item.id === current.id ? "secondary" : "ghost"}
                      onClick={() => setShown(item.id)}
                    >
                      {formatRelative(item.createdAt)}
                      {item.requestedBy && ` · ${item.requestedBy}`}
                    </Button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      ) : (
        <p className="text-sm text-muted-foreground">
          {resolved
            ? "Este bug ya está resuelto."
            : canRequest
              ? "Pide propuestas para ver cómo se resolvieron bugs parecidos."
              : "Todavía no se han pedido propuestas para este bug."}
        </p>
      )}
    </section>
  )
}
