import { useState } from "react"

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
import type { BugDetails, BugResolution } from "@/services/tasks/tasks.types"
import { BugResolutionSelect } from "./task-field-selects"

export interface ResolutionDraft {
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
export function ResolutionFields({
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
