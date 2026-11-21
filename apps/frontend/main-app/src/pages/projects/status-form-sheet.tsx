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
  FormSheetTitle,
  SubmitShortcut,
} from "@/components/form-sheet"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import { useCreateStatus, useUpdateStatus } from "@/hooks/queries/workflows/use-workflow-mutations"
import { getErrorMessage } from "@/lib/http/error-message"
import {
  STATUS_CATEGORIES,
  STATUS_CATEGORY_DESCRIPTIONS,
  STATUS_CATEGORY_LABELS,
} from "@/services/workflows/workflows.mappers"
import type { WorkflowStatus } from "@/services/workflows/workflows.types"
import { TaskStatusIcon } from "../tasks/task-badges"

// Same limits as StatusCreate/StatusUpdate in the domain API
const statusSchema = z.object({
  name: z.string().trim().min(1, "Introduce un nombre").max(50, "Máximo 50 caracteres"),
  category: z.enum(["todo", "in_progress", "done"]),
  isInitial: z.boolean(),
  connectAll: z.boolean(),
})

type StatusFormValues = z.infer<typeof statusSchema>

const CATEGORY_ITEMS = STATUS_CATEGORIES.map((category) => ({
  value: category,
  label: (
    <span className="inline-flex items-center gap-2">
      <TaskStatusIcon category={category} />
      {STATUS_CATEGORY_LABELS[category]}
    </span>
  ),
}))

interface StatusFormSheetProps {
  projectId: string
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Status to edit. Omit it to create a new one. */
  status?: WorkflowStatus
}

/** Create or edit a status of the project's workflow (project admin). */
export function StatusFormSheet({ projectId, open, onOpenChange, status }: StatusFormSheetProps) {
  const isEdit = !!status
  const createStatus = useCreateStatus(projectId)
  const updateStatus = useUpdateStatus(projectId, { inlineErrors: true })
  const mutation = isEdit ? updateStatus : createStatus

  const form = useForm<StatusFormValues>({
    resolver: zodResolver(statusSchema),
    mode: "onTouched",
    defaultValues: { name: "", category: "in_progress", isInitial: false, connectAll: true },
  })
  const category = useWatch({ control: form.control, name: "category" })

  const { reset } = form
  const resetCreate = createStatus.reset
  const resetUpdate = updateStatus.reset
  useEffect(() => {
    if (!open) return
    reset({
      name: status?.name ?? "",
      category: status?.category ?? "in_progress",
      isInitial: status?.isInitial ?? false,
      connectAll: true,
    })
    resetCreate()
    resetUpdate()
  }, [open, status, reset, resetCreate, resetUpdate])

  const onSuccess = () => {
    toast.add({ type: "success", title: isEdit ? "Estado actualizado" : "Estado creado" })
    onOpenChange(false)
  }

  const onSubmit = form.handleSubmit((values) => {
    if (status) {
      updateStatus.mutate(
        {
          statusId: status.id,
          input: {
            name: values.name,
            category: values.category,
            // Only "make it initial": the current initial status stops being it
            ...(values.isInitial && !status.isInitial && { isInitial: true as const }),
          },
        },
        { onSuccess },
      )
    } else {
      createStatus.mutate(values, { onSuccess })
    }
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>{isEdit ? "Editar estado" : "Nuevo estado"}</FormSheetTitle>
          <FormSheetDescription>
            {isEdit
              ? "Los cambios se aplican a todas las tareas que están en este estado."
              : "Se añade al final del flujo, como una nueva columna del tablero."}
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
                    {getErrorMessage(mutation.error, {
                      404: "El estado ya no existe. Recarga la página.",
                      409: "Ya hay un estado con ese nombre en el proyecto.",
                    })}
                  </AlertDescription>
                </Alert>
              )}
              <Controller
                name="name"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="status-name">Nombre</FieldLabel>
                    <Input
                      {...field}
                      id="status-name"
                      autoComplete="off"
                      autoFocus
                      placeholder="Bloqueado"
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="category"
                control={form.control}
                render={({ field }) => (
                  <Field>
                    <FieldLabel htmlFor="status-category">Categoría</FieldLabel>
                    <Select
                      items={CATEGORY_ITEMS}
                      value={field.value}
                      onValueChange={(value) => value && field.onChange(value)}
                    >
                      <SelectTrigger id="status-category" className="w-full">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectGroup>
                          {CATEGORY_ITEMS.map((item) => (
                            <SelectItem key={item.value} value={item.value}>
                              {item.label}
                            </SelectItem>
                          ))}
                        </SelectGroup>
                      </SelectContent>
                    </Select>
                    <FieldDescription>{STATUS_CATEGORY_DESCRIPTIONS[category]}</FieldDescription>
                  </Field>
                )}
              />
              <Controller
                name="isInitial"
                control={form.control}
                render={({ field }) => (
                  <Field orientation="horizontal">
                    <Checkbox
                      id="status-initial"
                      checked={field.value}
                      onCheckedChange={field.onChange}
                      // The initial status can only stop being it by making another one initial
                      disabled={status?.isInitial}
                    />
                    <FieldContent>
                      <FieldLabel htmlFor="status-initial">Estado inicial</FieldLabel>
                      <FieldDescription>
                        {status?.isInitial
                          ? "Para cambiarlo, marca otro estado como inicial."
                          : "Las tareas nuevas empiezan aquí. Sustituye al estado inicial actual."}
                      </FieldDescription>
                    </FieldContent>
                  </Field>
                )}
              />
              {!isEdit && (
                <Controller
                  name="connectAll"
                  control={form.control}
                  render={({ field }) => (
                    <Field orientation="horizontal">
                      <Checkbox
                        id="status-connect-all"
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                      <FieldContent>
                        <FieldLabel htmlFor="status-connect-all">
                          Permitir mover desde y hacia cualquier estado
                        </FieldLabel>
                        <FieldDescription>
                          Si lo desmarcas, empezará sin transiciones y tendrás que definirlas en la
                          tabla.
                        </FieldDescription>
                      </FieldContent>
                    </Field>
                  )}
                />
              )}
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending && <Spinner data-icon="inline-start" />}
              {isEdit ? "Guardar" : "Crear"}
            <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
