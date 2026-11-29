import { Separator } from "@/components/ui/separator"
import type { BugDetails } from "@/services/tasks/tasks.types"
import { BugResolutionBlock } from "./bug-resolution"

/** Steps to reproduce, environment and affected version of a bug. */
function BugTexts({ bug }: { bug: BugDetails }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <h3 className="text-xs text-muted-foreground">Pasos para reproducir</h3>
        {bug.stepsToReproduce ? (
          <pre className="rounded-2xl bg-muted/50 p-3 font-mono text-sm whitespace-pre-wrap">
            {bug.stepsToReproduce}
          </pre>
        ) : (
          <p className="text-sm text-muted-foreground">Sin indicar.</p>
        )}
      </div>
      <dl className="grid gap-3 text-sm sm:grid-cols-2">
        <div className="flex flex-col gap-1">
          <dt className="text-xs text-muted-foreground">Entorno</dt>
          <dd className={bug.environment ? undefined : "text-muted-foreground"}>
            {bug.environment ?? "Sin indicar"}
          </dd>
        </div>
        <div className="flex flex-col gap-1">
          <dt className="text-xs text-muted-foreground">Versión afectada</dt>
          <dd className={bug.affectedVersion ? "font-mono" : "text-muted-foreground"}>
            {bug.affectedVersion ?? "Sin indicar"}
          </dd>
        </div>
      </dl>
    </div>
  )
}

/**
 * Steps to reproduce, environment, affected version and resolution of a bug. Read only:
 * edited from the task's menu, with the form.
 */
export function BugDetailsSection({ bug }: { bug: BugDetails }) {
  return (
    <section className="flex flex-col gap-3" aria-label="Datos del bug">
      <BugTexts bug={bug} />
      <Separator />
      <BugResolutionBlock bug={bug} />
    </section>
  )
}
