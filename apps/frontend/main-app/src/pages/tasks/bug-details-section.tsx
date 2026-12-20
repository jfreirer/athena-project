import type { BugDetails } from "@/services/tasks/tasks.types"
import { BUG_RESOLUTION_LABELS } from "@/services/tasks/tasks.mappers"

/** A value of the bug's data, with the name of its field above. */
function Field({ label, children, wide }: { label: string; children: React.ReactNode; wide?: boolean }) {
  return (
    <div className={wide ? "flex flex-col gap-1 sm:col-span-full" : "flex flex-col gap-1"}>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="whitespace-pre-wrap">{children}</dd>
    </div>
  )
}

/**
 * Steps to reproduce, environment, affected version and resolution of a bug. Read only:
 * edited from the task's menu, with the form.
 */
export function BugDetailsSection({ bug }: { bug: BugDetails }) {
  const documented = bug.resolution || bug.rootCause || bug.resolutionSummary || bug.fixedInVersion
  return (
    <section className="flex flex-col gap-3" aria-label="Datos del bug">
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
      <dl className="grid gap-3 text-sm sm:grid-cols-4">
        <Field label="Entorno">
          <span className={bug.environment ? undefined : "text-muted-foreground"}>
            {bug.environment ?? "Sin indicar"}
          </span>
        </Field>
        <Field label="Versión afectada">
          <span className={bug.affectedVersion ? "font-mono" : "text-muted-foreground"}>
            {bug.affectedVersion ?? "Sin indicar"}
          </span>
        </Field>
        <Field label="Resolución">
          <span className={bug.resolution ? undefined : "text-muted-foreground"}>
            {bug.resolution ? BUG_RESOLUTION_LABELS[bug.resolution] : "Sin indicar"}
          </span>
        </Field>
        <Field label="Versión corregida">
          <span className={bug.fixedInVersion ? "font-mono" : "text-muted-foreground"}>
            {bug.fixedInVersion ?? "Sin indicar"}
          </span>
        </Field>
      </dl>
      {documented ? (
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          <Field label="Causa raíz" wide>
            <span className={bug.rootCause ? undefined : "text-muted-foreground"}>
              {bug.rootCause ?? "Sin indicar"}
            </span>
          </Field>
          <Field label="Solución aplicada" wide>
            <span className={bug.resolutionSummary ? undefined : "text-muted-foreground"}>
              {bug.resolutionSummary ?? "Sin indicar"}
            </span>
          </Field>
        </dl>
      ) : (
        <p className="text-sm text-muted-foreground">Sin documentar.</p>
      )}
    </section>
  )
}
