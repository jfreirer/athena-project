import { useState, type FormEvent } from "react"
import { PencilSimpleIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { BUG_RESOLUTION_LABELS } from "@/services/tasks/tasks.mappers"
import type { BugDetails, BugResolution, TaskUpdateInput } from "@/services/tasks/tasks.types"
import { BugResolutionSelect } from "./task-field-selects"

type Update = (input: TaskUpdateInput, options?: { onSuccess?: () => void }) => void

interface ResolutionDraft {
  resolution: BugResolution | null
  rootCause: string
  resolutionSummary: string
  fixedInVersion: string
}

const draftOf = (bug: BugDetails): ResolutionDraft => ({
  resolution: bug.resolution,
  rootCause: bug.rootCause ?? "",
  resolutionSummary: bug.resolutionSummary ?? "",
  fixedInVersion: bug.fixedInVersion ?? "",
})

const resolutionInput = (draft: ResolutionDraft): Partial<BugDetails> => ({
  resolution: draft.resolution,
  rootCause: draft.rootCause.trim() || null,
  resolutionSummary: draft.resolutionSummary.trim() || null,
  fixedInVersion: draft.fixedInVersion.trim() || null,
})

/** Resolution, root cause, what was done and fixed version, edited together. */
function ResolutionFields({
  draft,
  onChange,
  idPrefix,
  autoFocus,
}: {
  draft: ResolutionDraft
  onChange: (draft: ResolutionDraft) => void
  idPrefix: string
  autoFocus?: boolean
}) {
  return (
    <FieldGroup className="gap-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field>
          <FieldLabel htmlFor={`${idPrefix}-resolution`}>Resolución</FieldLabel>
          <BugResolutionSelect
            id={`${idPrefix}-resolution`}
            value={draft.resolution}
            onChange={(resolution) => onChange({ ...draft, resolution })}
          />
        </Field>
        <Field>
          <FieldLabel htmlFor={`${idPrefix}-fixed-version`}>Versión corregida</FieldLabel>
          <Input
            id={`${idPrefix}-fixed-version`}
            value={draft.fixedInVersion}
            onChange={(event) => onChange({ ...draft, fixedInVersion: event.target.value })}
            maxLength={50}
            placeholder="p. ej. 2.3.1"
          />
        </Field>
      </div>
      <Field>
        <FieldLabel htmlFor={`${idPrefix}-root-cause`}>Causa raíz</FieldLabel>
        <Textarea
          id={`${idPrefix}-root-cause`}
          value={draft.rootCause}
          onChange={(event) => onChange({ ...draft, rootCause: event.target.value })}
          maxLength={10000}
          autoFocus={autoFocus}
          placeholder="Qué lo provocaba"
          className="min-h-20"
        />
      </Field>
      <Field>
        <FieldLabel htmlFor={`${idPrefix}-summary`}>Solución aplicada</FieldLabel>
        <Textarea
          id={`${idPrefix}-summary`}
          value={draft.resolutionSummary}
          onChange={(event) => onChange({ ...draft, resolutionSummary: event.target.value })}
          maxLength={10000}
          placeholder="Qué se hizo para resolverlo"
          className="min-h-20"
        />
        <FieldDescription>
          Sirve de referencia para proponer soluciones a bugs parecidos en el futuro.
        </FieldDescription>
      </Field>
    </FieldGroup>
  )
}

/**
 * Shown when a bug is moved to a finished status: optionally document how it was
 * resolved, saved together with the status change.
 */
export function BugResolutionDialog({
  bug,
  open,
  onCancel,
  onConfirm,
  saving,
}: {
  bug: BugDetails
  open: boolean
  onCancel: () => void
  /** With the resolution fields, or without them ("Cerrar sin documentar"). */
  onConfirm: (bug: Partial<BugDetails> | null) => void
  saving: boolean
}) {
  const [draft, setDraft] = useState<ResolutionDraft>(() => ({
    ...draftOf(bug),
    resolution: bug.resolution ?? "fixed",
  }))

  return (
    <Dialog open={open} onOpenChange={(next) => !next && onCancel()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>¿Cómo se resolvió?</DialogTitle>
          <DialogDescription>
            Opcional. Documentarlo ayuda a resolver antes los bugs parecidos.
          </DialogDescription>
        </DialogHeader>
        <ResolutionFields draft={draft} onChange={setDraft} idPrefix="close-bug" autoFocus />
        <DialogFooter>
          <Button variant="ghost" disabled={saving} onClick={onCancel}>
            Cancelar
          </Button>
          <Button variant="outline" disabled={saving} onClick={() => onConfirm(null)}>
            Cerrar sin documentar
          </Button>
          <Button disabled={saving} onClick={() => onConfirm(resolutionInput(draft))}>
            {saving && <Spinner data-icon="inline-start" />}
            Guardar y cerrar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** The resolution of a bug in its "Datos del bug" section, read or edited in place. */
export function BugResolutionBlock({
  bug,
  editable,
  update,
  saving,
}: {
  bug: BugDetails
  editable: boolean
  update: Update
  saving: boolean
}) {
  const [draft, setDraft] = useState<ResolutionDraft | null>(null)

  if (draft) {
    const onSubmit = (event: FormEvent) => {
      event.preventDefault()
      update({ bug: resolutionInput(draft) }, { onSuccess: () => setDraft(null) })
    }
    return (
      <form onSubmit={onSubmit} className="flex flex-col gap-3">
        <ResolutionFields draft={draft} onChange={setDraft} idPrefix="bug-detail" autoFocus />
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

  const documented =
    bug.resolution || bug.rootCause || bug.resolutionSummary || bug.fixedInVersion
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2">
        <h3 className="text-xs text-muted-foreground">Resolución</h3>
        {editable && (
          <Button variant="ghost" size="sm" onClick={() => setDraft(draftOf(bug))}>
            <PencilSimpleIcon data-icon="inline-start" />
            {documented ? "Editar" : "Documentar"}
          </Button>
        )}
      </div>
      {documented ? (
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          <div className="flex flex-col gap-1">
            <dt className="text-xs text-muted-foreground">Resolución</dt>
            <dd className={bug.resolution ? undefined : "text-muted-foreground"}>
              {bug.resolution ? BUG_RESOLUTION_LABELS[bug.resolution] : "Sin indicar"}
            </dd>
          </div>
          <div className="flex flex-col gap-1">
            <dt className="text-xs text-muted-foreground">Versión corregida</dt>
            <dd className={bug.fixedInVersion ? "font-mono" : "text-muted-foreground"}>
              {bug.fixedInVersion ?? "Sin indicar"}
            </dd>
          </div>
          <div className="flex flex-col gap-1 sm:col-span-2">
            <dt className="text-xs text-muted-foreground">Causa raíz</dt>
            <dd className={bug.rootCause ? "whitespace-pre-wrap" : "text-muted-foreground"}>
              {bug.rootCause ?? "Sin indicar"}
            </dd>
          </div>
          <div className="flex flex-col gap-1 sm:col-span-2">
            <dt className="text-xs text-muted-foreground">Solución aplicada</dt>
            <dd className={bug.resolutionSummary ? "whitespace-pre-wrap" : "text-muted-foreground"}>
              {bug.resolutionSummary ?? "Sin indicar"}
            </dd>
          </div>
        </dl>
      ) : (
        <p className="text-sm text-muted-foreground">Sin documentar.</p>
      )}
    </div>
  )
}
