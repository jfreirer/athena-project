import { useEffect } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { WarningCircleIcon } from "@phosphor-icons/react"
import { Controller, useForm, useWatch } from "react-hook-form"
import { z } from "zod"

import {
  FormSheet,
  FormSheetBody,
  FormSheetClose,
  FormSheetContent,
  FormSheetDescription,
  FormSheetFooter,
  FormSheetForm,
  FormSheetHeader,
  FormSheetRow,
  FormSheetTitle,
  SubmitShortcut,
} from "@/components/form-sheet"
import { DatePicker } from "@/components/date-picker"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "@/components/ui/toast"
import { TIME_ERROR_MESSAGES, useLogTime, useUpdateTimeEntry } from "@/hooks/queries/time/use-time"
import { formatDuration, parseDuration } from "@/lib/duration"
import { localToday } from "@/lib/format"
import { getErrorMessage } from "@/lib/http/error-message"
import type { TimeEntry } from "@/services/time/time.types"

const MAX_MINUTES = 24 * 60

// Same rules as TimeEntryCreate in the domain API
const entrySchema = z.object({
  workDate: z
    .string()
    .min(1, "Indica el día")
    .refine((value) => value <= localToday(), "No se pueden registrar horas en días futuros"),
  duration: z
    .string()
    .trim()
    .min(1, "Indica cuánto tiempo")
    .refine((value) => parseDuration(value) !== null, "Escribe una duración como 1h 30m, 1.5h o 90m")
    .refine((value) => (parseDuration(value) ?? 0) <= MAX_MINUTES, "Máximo 24 horas por registro"),
  comment: z.string().trim().max(500, "Máximo 500 caracteres"),
})

type EntryFormValues = z.infer<typeof entrySchema>

interface TimeEntrySheetProps {
  projectId: string
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Task, bug or subtask the time is logged on (when creating). */
  task: { number: number; identifier: string; title: string }
  /** Entry to edit. Omit it to log new time. */
  entry?: TimeEntry
}

/** Logs time on a task (as the current user) or edits an entry. */
export function TimeEntrySheet({ projectId, open, onOpenChange, task, entry }: TimeEntrySheetProps) {
  const isEdit = !!entry
  const logTime = useLogTime(projectId)
  const updateEntry = useUpdateTimeEntry(projectId)
  const mutation = isEdit ? updateEntry : logTime

  const form = useForm<EntryFormValues>({
    resolver: zodResolver(entrySchema),
    mode: "onTouched",
    defaultValues: { workDate: localToday(), duration: "", comment: "" },
  })
  const duration = useWatch({ control: form.control, name: "duration" })
  const parsed = parseDuration(duration)

  const { reset } = form
  const resetLog = logTime.reset
  const resetUpdate = updateEntry.reset
  useEffect(() => {
    if (!open) return
    reset({
      workDate: entry?.workDate ?? localToday(),
      duration: entry ? formatDuration(entry.minutes) : "",
      comment: entry?.comment ?? "",
    })
    resetLog()
    resetUpdate()
  }, [open, entry, reset, resetLog, resetUpdate])

  const onSuccess = () => {
    toast.add({ type: "success", title: isEdit ? "Registro actualizado" : "Horas registradas" })
    onOpenChange(false)
  }

  const onSubmit = form.handleSubmit((values) => {
    const input = {
      workDate: values.workDate,
      minutes: parseDuration(values.duration)!,
      comment: values.comment || null,
    }
    if (entry) updateEntry.mutate({ entryId: entry.id, input }, { onSuccess })
    else logTime.mutate({ number: task.number, input }, { onSuccess })
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent size="md">
        <FormSheetHeader>
          <FormSheetTitle>{isEdit ? "Editar registro" : "Registrar horas"}</FormSheetTitle>
          <FormSheetDescription>
            {isEdit ? entry.task.identifier : task.identifier} · {isEdit ? entry.task.title : task.title}
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            <FieldGroup>
              {mutation.isError && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo guardar</AlertTitle>
                  <AlertDescription>
                    {getErrorMessage(mutation.error, TIME_ERROR_MESSAGES)}
                  </AlertDescription>
                </Alert>
              )}
              <FormSheetRow>
                <Controller
                  name="duration"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="time-duration">Tiempo</FieldLabel>
                      <Input
                        {...field}
                        id="time-duration"
                        autoComplete="off"
                        autoFocus
                        placeholder="1h 30m"
                        aria-invalid={fieldState.invalid}
                      />
                      <FieldDescription>
                        {parsed !== null && parsed <= MAX_MINUTES
                          ? `Se registrarán ${formatDuration(parsed)}.`
                          : "Por ejemplo: 1h 30m, 1.5h, 90m o 2."}
                      </FieldDescription>
                      {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                    </Field>
                  )}
                />
                <Controller
                  name="workDate"
                  control={form.control}
                  render={({ field, fieldState }) => (
                    <Field data-invalid={fieldState.invalid}>
                      <FieldLabel htmlFor="time-date">Día</FieldLabel>
                      <DatePicker
                        id="time-date"
                        value={field.value || null}
                        onChange={(value) => field.onChange(value ?? "")}
                        max={localToday()}
                        aria-invalid={fieldState.invalid}
                      />
                      {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                    </Field>
                  )}
                />
              </FormSheetRow>
              <Controller
                name="comment"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="time-comment" optional>
                      Comentario
                    </FieldLabel>
                    <Textarea
                      {...field}
                      id="time-comment"
                      placeholder="Qué se hizo"
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending && <Spinner data-icon="inline-start" />}
              {isEdit ? "Guardar" : "Registrar"}
              <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
