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
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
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
import { useUpdateMember } from "@/hooks/queries/members/use-update-member"
import { getErrorMessage } from "@/lib/http/error-message"
import type { Member, MemberChanges } from "@/services/members/members.types"
import {
  ORGANIZATION_ROLE_DESCRIPTIONS,
  ORGANIZATION_ROLE_LABELS,
} from "@/services/organizations/organizations.mappers"
import type { OrganizationRole } from "@/services/organizations/organizations.types"

const ROLE_ITEMS = (Object.keys(ORGANIZATION_ROLE_LABELS) as OrganizationRole[]).map((role) => ({
  value: role,
  label: ORGANIZATION_ROLE_LABELS[role],
}))

// Same limit as FullName in the domain API
const editSchema = z.object({
  fullName: z.string().trim().max(255, "Máximo 255 caracteres"),
  role: z.enum(["admin", "member", "contributor"]),
})

type EditFormValues = z.infer<typeof editSchema>

interface MemberEditSheetProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  member: Member
  organizationName: string
}

/**
 * Edits a member's name and role in one go (organization admin: members of its own
 * organization; superadmin: those of any organization). The name is the one of their
 * account, so it changes in every organization they are in; the email and the password
 * belong to the person.
 */
export function MemberEditSheet({
  open,
  onOpenChange,
  member,
  organizationName,
}: MemberEditSheetProps) {
  const updateMember = useUpdateMember()
  const form = useForm<EditFormValues>({
    resolver: zodResolver(editSchema),
    mode: "onTouched",
    defaultValues: { fullName: "", role: "member" },
  })
  const role = form.watch("role")

  // Load the current values every time the panel opens
  const { reset } = form
  const resetMutation = updateMember.reset
  useEffect(() => {
    if (!open) return
    reset({ fullName: member.fullName ?? "", role: member.role })
    resetMutation()
  }, [open, member.fullName, member.role, reset, resetMutation])

  const onSubmit = form.handleSubmit(({ fullName, role: nextRole }) => {
    // Only what changed is sent
    const changes: MemberChanges = {}
    if (fullName !== (member.fullName ?? "")) changes.fullName = fullName || null
    if (nextRole !== member.role) changes.role = nextRole
    if (Object.keys(changes).length === 0) {
      onOpenChange(false)
      return
    }
    updateMember.mutate(
      { userId: member.id, changes },
      {
        onSuccess: () => {
          toast.add({ type: "success", title: "Usuario actualizado", description: member.email })
          onOpenChange(false)
        },
      },
    )
  })

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Editar usuario</FormSheetTitle>
          <FormSheetDescription>
            Cambia el nombre y el rol de {member.email} en {organizationName}.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            <FieldGroup>
              {updateMember.isError && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo guardar</AlertTitle>
                  <AlertDescription>
                    {getErrorMessage(updateMember.error, {
                      403: "Solo un superadministrador puede editar a un superadministrador.",
                      404: "Ese usuario ya no pertenece a la organización.",
                      409: "La organización debe tener al menos un administrador.",
                      422: "Los datos introducidos no son válidos.",
                    })}
                  </AlertDescription>
                </Alert>
              )}
              <Controller
                name="fullName"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="member-full-name">Nombre completo</FieldLabel>
                    <Input
                      {...field}
                      id="member-full-name"
                      autoComplete="off"
                      autoFocus
                      placeholder="Ana García"
                      aria-invalid={fieldState.invalid}
                    />
                    <FieldDescription>
                      Es el nombre de su cuenta: también lo verá en el resto de organizaciones en las
                      que esté. Si lo dejas vacío se mostrará su correo.
                    </FieldDescription>
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="role"
                control={form.control}
                render={({ field }) => (
                  <Field>
                    <FieldLabel htmlFor="member-role">Rol en {organizationName}</FieldLabel>
                    <Select
                      items={ROLE_ITEMS}
                      value={field.value}
                      onValueChange={(value) => value && field.onChange(value)}
                    >
                      <SelectTrigger id="member-role" className="w-full">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectGroup>
                          {ROLE_ITEMS.map((item) => (
                            <SelectItem key={item.value} value={item.value}>
                              {item.label}
                            </SelectItem>
                          ))}
                        </SelectGroup>
                      </SelectContent>
                    </Select>
                    <FieldDescription>{ORGANIZATION_ROLE_DESCRIPTIONS[role]}</FieldDescription>
                  </Field>
                )}
              />
              <Field>
                <FieldLabel htmlFor="member-email">Correo electrónico</FieldLabel>
                <Input id="member-email" value={member.email} readOnly disabled />
                <FieldDescription>
                  El correo y la contraseña solo los cambia la propia persona desde su perfil.
                </FieldDescription>
              </Field>
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            <Button type="submit" disabled={updateMember.isPending}>
              {updateMember.isPending && <Spinner data-icon="inline-start" />}
              Guardar
            <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
