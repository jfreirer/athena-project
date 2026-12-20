import { useEffect } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { WarningCircleIcon } from "@phosphor-icons/react"
import { Controller, useForm } from "react-hook-form"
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
import { useCreateTeam, useUpdateTeam } from "@/hooks/queries/teams/use-team-mutations"
import { getErrorMessage } from "@/lib/http/error-message"
import type { Team } from "@/services/teams/teams.types"

// Same limits as TeamCreate/TeamUpdate in the domain API
const teamSchema = z.object({
  name: z.string().trim().min(1, "Introduce un nombre").max(100, "Máximo 100 caracteres"),
  description: z.string().trim().max(500, "Máximo 500 caracteres"),
})

type TeamFormValues = z.infer<typeof teamSchema>

interface TeamFormSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Team to edit. Omit it to create a new one. */
  team?: Team
  onSaved?: (team: Team) => void
}

/** Create or edit a team of the active organization (admin/superadmin). */
export function TeamFormSheet({ open, onOpenChange, team, onSaved }: TeamFormSheetProps) {
  const isEdit = !!team
  const createTeam = useCreateTeam()
  const updateTeam = useUpdateTeam()
  const mutation = isEdit ? updateTeam : createTeam

  const form = useForm<TeamFormValues>({
    resolver: zodResolver(teamSchema),
    mode: "onTouched",
    defaultValues: { name: "", description: "" },
  })

  // Load the team (or blank values) every time the panel opens
  const { reset } = form
  const resetCreate = createTeam.reset
  const resetUpdate = updateTeam.reset
  useEffect(() => {
    if (!open) return
    reset({ name: team?.name ?? "", description: team?.description ?? "" })
    resetCreate()
    resetUpdate()
  }, [open, team, reset, resetCreate, resetUpdate])

  const onSuccess = (saved: Team) => {
    toast.add({
      type: "success",
      title: isEdit ? "Equipo actualizado" : "Equipo creado",
      description: isEdit ? undefined : `Ya puedes añadir miembros a ${saved.name}.`,
    })
    onOpenChange(false)
    onSaved?.(saved)
  }

  const onSubmit = form.handleSubmit(({ name, description }) => {
    const input = { name, description: description || null }
    if (team) {
      updateTeam.mutate({ teamId: team.id, input }, { onSuccess })
    } else {
      createTeam.mutate(input, { onSuccess })
    }
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>{isEdit ? "Editar equipo" : "Nuevo equipo"}</FormSheetTitle>
          <FormSheetDescription>
            {isEdit
              ? "Cambia el nombre o la descripción del equipo."
              : "Crea un grupo de trabajo dentro de la organización."}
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
                      404: "El equipo ya no existe. Recarga la página.",
                      409: "Ya existe un equipo con ese nombre en la organización.",
                      422: "Los datos introducidos no son válidos.",
                    })}
                  </AlertDescription>
                </Alert>
              )}
              <Controller
                name="name"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="team-name">Nombre</FieldLabel>
                    <Input
                      {...field}
                      id="team-name"
                      autoComplete="off"
                      autoFocus
                      placeholder="Backend"
                      aria-invalid={fieldState.invalid}
                    />
                    <FieldDescription>Único en la organización.</FieldDescription>
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="description"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="team-description" optional>
                      Descripción
                    </FieldLabel>
                    <Textarea
                      {...field}
                      id="team-description"
                      placeholder="APIs, base de datos e integraciones"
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
              {isEdit ? "Guardar" : "Crear"}
            <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
