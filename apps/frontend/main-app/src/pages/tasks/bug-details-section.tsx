import { useState, type FormEvent } from "react"
import { PencilSimpleIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { BUG_SEVERITY_DESCRIPTIONS } from "@/services/tasks/tasks.mappers"
import type { BugDetails, TaskUpdateInput } from "@/services/tasks/tasks.types"
import { BugResolutionBlock } from "./bug-resolution"
import { BugSeverityBadge } from "./task-badges"
import { BugSeveritySelect } from "./task-field-selects"

type Update = (input: TaskUpdateInput, options?: { onSuccess?: () => void }) => void

interface BugDetailsSectionProps {
  bug: BugDetails
  editable: boolean
  update: Update
  saving: boolean
}

type Draft = { stepsToReproduce: string; environment: string; affectedVersion: string }

/** Steps to reproduce, environment and affected version of a bug, read or edited together. */
function BugTexts({ bug, editable, update, saving }: BugDetailsSectionProps) {
  const [draft, setDraft] = useState<Draft | null>(null)

  if (draft) {
    const onSubmit = (event: FormEvent) => {
      event.preventDefault()
      const next = {
        stepsToReproduce: draft.stepsToReproduce.trim() || null,
        environment: draft.environment.trim() || null,
        affectedVersion: draft.affectedVersion.trim() || null,
      }
      update({ bug: next }, { onSuccess: () => setDraft(null) })
    }
    return (
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <FieldGroup className="gap-3">
          <Field>
            <FieldLabel htmlFor="bug-detail-steps">Pasos para reproducir</FieldLabel>
            <Textarea
              id="bug-detail-steps"
              value={draft.stepsToReproduce}
              onChange={(event) => setDraft({ ...draft, stepsToReproduce: event.target.value })}
              maxLength={20000}
              autoFocus
              className="min-h-32 font-mono text-xs"
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field>
              <FieldLabel htmlFor="bug-detail-environment">Entorno</FieldLabel>
              <Input
                id="bug-detail-environment"
                value={draft.environment}
                onChange={(event) => setDraft({ ...draft, environment: event.target.value })}
                maxLength={255}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="bug-detail-version">Versión afectada</FieldLabel>
              <Input
                id="bug-detail-version"
                value={draft.affectedVersion}
                onChange={(event) => setDraft({ ...draft, affectedVersion: event.target.value })}
                maxLength={50}
              />
            </Field>
          </div>
        </FieldGroup>
        <div className="flex gap-2">
          <Button type="submit" size="sm" disabled={saving}>
            {saving && <Spinner data-icon="inline-start" />}
            Guardar
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => setDraft(null)}>
            Cancelar
          </Button>
        </div>
      </form>
    )
  }

  const startEditing = () =>
    setDraft({
      stepsToReproduce: bug.stepsToReproduce ?? "",
      environment: bug.environment ?? "",
      affectedVersion: bug.affectedVersion ?? "",
    })

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-1">
        <div className="flex items-center justify-between gap-2">
          <h3 className="text-xs text-muted-foreground">Pasos para reproducir</h3>
          {editable && (
            <Button variant="ghost" size="sm" onClick={startEditing}>
              <PencilSimpleIcon data-icon="inline-start" />
              Editar
            </Button>
          )}
        </div>
        {bug.stepsToReproduce ? (
          <pre className="rounded-2xl bg-muted/50 p-3 font-mono text-xs whitespace-pre-wrap">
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
 * Severity of a bug, with what it means. Shown under the bug's title, in its general
 * information.
 */
export function BugSeverityField({
  bug,
  editable,
  update,
}: Pick<BugDetailsSectionProps, "bug" | "editable" | "update">) {
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex items-center gap-2">
        <span className="text-xs text-muted-foreground">
          Severidad
        </span>
        {editable ? (
          <BugSeveritySelect
            value={bug.severity}
            onChange={(severity) => update({ bug: { severity } })}
            aria-label="Severidad"
            className="w-36"
          />
        ) : (
          <BugSeverityBadge severity={bug.severity} />
        )}
      </div>
      <p className="text-xs text-muted-foreground">{BUG_SEVERITY_DESCRIPTIONS[bug.severity]}</p>
    </div>
  )
}

/**
 * Steps to reproduce, environment and affected version of a bug (its "Datos del bug"
 * tab). The severity lives under the title (`BugSeverityField`).
 */
export function BugDetailsSection(props: BugDetailsSectionProps) {
  return (
    <section className="flex flex-col gap-3 rounded-xl border p-4" aria-labelledby="bug-details-title">
      <h2 id="bug-details-title" className="text-sm font-medium">
        Datos del bug
      </h2>
      <BugTexts {...props} />
      <Separator />
      <BugResolutionBlock {...props} />
    </section>
  )
}
