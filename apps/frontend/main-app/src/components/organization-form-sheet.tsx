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
import { toast } from "@/components/ui/toast"
import { useCreateOrganization } from "@/hooks/queries/organizations/use-create-organization"
import { useUpdateOrganization } from "@/hooks/queries/organizations/use-update-organization"
import { getErrorMessage } from "@/lib/http/error-message"
import type { Organization } from "@/services/organizations/organizations.types"

const organizationSchema = z.object({
  name: z.string().trim().min(1, "Introduce un nombre").max(255, "Máximo 255 caracteres"),
  description: z.string().trim().max(255, "Máximo 255 caracteres"),
})

type OrganizationFormValues = z.infer<typeof organizationSchema>

interface OrganizationFormSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Organization to edit. Omit it to create a new one (superadmin only). */
  organization?: Organization
  onSaved?: (organization: Organization) => void
}

export function OrganizationFormSheet({
  open,
  onOpenChange,
  organization,
  onSaved,
}: OrganizationFormSheetProps) {
  const isEdit = !!organization
  const createOrganization = useCreateOrganization()
  const updateOrganization = useUpdateOrganization()
  const mutation = isEdit ? updateOrganization : createOrganization

  const form = useForm<OrganizationFormValues>({
    resolver: zodResolver(organizationSchema),
    mode: "onTouched",
    defaultValues: { name: "", description: "" },
  })

  // Load the organization (or blank values) every time the panel opens
  const { reset } = form
  const resetCreate = createOrganization.reset
  const resetUpdate = updateOrganization.reset
  useEffect(() => {
    if (!open) return
    reset({ name: organization?.name ?? "", description: organization?.description ?? "" })
    resetCreate()
    resetUpdate()
  }, [open, organization, reset, resetCreate, resetUpdate])

  const onSuccess = (saved: Organization) => {
    toast.add({
      type: "success",
      title: isEdit ? "Organización actualizada" : "Organización creada",
      description: isEdit
        ? undefined
        : `Añade a su primer administrador desde la página de usuarios de ${saved.name}.`,
    })
    onOpenChange(false)
    onSaved?.(saved)
  }

  const onSubmit = form.handleSubmit(({ name, description }) => {
    const input = { name, description: description || null }
    if (organization) {
      updateOrganization.mutate({ organizationId: organization.id, input }, { onSuccess })
    } else {
      createOrganization.mutate(input, { onSuccess })
    }
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>{isEdit ? "Editar organización" : "Nueva organización"}</FormSheetTitle>
          <FormSheetDescription>
            {isEdit
              ? "Cambia el nombre o la descripción de la organización."
              : "Crea una organización vacía. Después podrás añadir a sus usuarios."}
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
                      409: "Ya existe una organización con ese nombre.",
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
                    <FieldLabel htmlFor="organization-name">Nombre</FieldLabel>
                    <Input
                      {...field}
                      id="organization-name"
                      autoComplete="off"
                      autoFocus
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="description"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="organization-description" optional>
                      Descripción
                    </FieldLabel>
                    <Input
                      {...field}
                      id="organization-description"
                      autoComplete="off"
                      placeholder="Qué hace esta organización"
                      aria-invalid={fieldState.invalid}
                    />
                    <FieldDescription>Texto libre que describe la organización.</FieldDescription>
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
