import { useState } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { WarningCircleIcon, InfoIcon, UserPlusIcon } from "@phosphor-icons/react"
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
  FormSheetTrigger,
} from "@/components/form-sheet"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { usePermissions } from "@/hooks/use-permissions"
import { Switch } from "@/components/ui/switch"
import { Button } from "@/components/ui/button"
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
import { toast } from "@/components/ui/toast"
import { Spinner } from "@/components/ui/spinner"
import { useAddMember } from "@/hooks/queries/members/use-add-member"
import { getErrorMessage } from "@/lib/http/error-message"
import { isUnknownUserError } from "@/services/members/members.service"
import {
  ORGANIZATION_ROLE_DESCRIPTIONS,
  ORGANIZATION_ROLE_LABELS,
  ORGANIZATION_ROLE_NOUNS,
} from "@/services/organizations/organizations.mappers"
import type { OrganizationRole } from "@/services/organizations/organizations.types"

const ROLE_ITEMS = (Object.keys(ORGANIZATION_ROLE_LABELS) as OrganizationRole[]).map((role) => ({
  value: role,
  label: ORGANIZATION_ROLE_LABELS[role],
}))

const addMemberSchema = z
  .object({
    email: z
      .string()
      .trim()
      .min(1, "Introduce el correo electrónico")
      .pipe(z.email("Introduce un correo electrónico válido")),
    role: z.enum(["admin", "member", "contributor"]),
    /** Set once the API says no account has this email. */
    createAccount: z.boolean(),
    fullName: z.string().trim().max(255, "Máximo 255 caracteres"),
    password: z.string(),
    /** Platform role for the new account (superadmins only). */
    isSuperadmin: z.boolean(),
  })
  .superRefine((values, context) => {
    if (!values.createAccount) return
    if (values.password.length < 8 || values.password.length > 128) {
      context.addIssue({
        code: "custom",
        path: ["password"],
        message: "La contraseña debe tener entre 8 y 128 caracteres",
      })
    }
  })

type AddMemberFormValues = z.infer<typeof addMemberSchema>

const DEFAULT_VALUES: AddMemberFormValues = {
  email: "",
  role: "member",
  createAccount: false,
  fullName: "",
  password: "",
  isSuperadmin: false,
}

/** Adds a user to the active organization, creating the account if it doesn't exist. */
export function AddMemberSheet() {
  const [open, setOpen] = useState(false)
  const addMember = useAddMember()
  const { can } = usePermissions()
  const canCreateSuperadmin = can("superadmins:manage")

  const form = useForm<AddMemberFormValues>({
    resolver: zodResolver(addMemberSchema),
    mode: "onTouched",
    defaultValues: DEFAULT_VALUES,
  })
  const createAccount = form.watch("createAccount")
  const role = form.watch("role")

  const onOpenChange = (next: boolean) => {
    setOpen(next)
    if (!next) {
      form.reset(DEFAULT_VALUES)
      addMember.reset()
    }
  }

  const onSubmit = form.handleSubmit((values) => {
    addMember.mutate(
      {
        email: values.email,
        role: values.role,
        fullName: values.createAccount ? values.fullName : null,
        password: values.createAccount ? values.password : null,
        // Only a superadmin can ask for it, and only a new account takes it
        isSuperadmin: canCreateSuperadmin && values.createAccount && values.isSuperadmin,
      },
      {
        onSuccess: (member) => {
          toast.add({
            type: "success",
            title: values.createAccount ? "Cuenta creada y añadida" : "Usuario añadido",
            description: `${member.email} ya es ${ORGANIZATION_ROLE_NOUNS[member.role]} de la organización.`,
          })
          onOpenChange(false)
        },
        onError: (error) => {
          if (isUnknownUserError(error)) {
            form.setValue("createAccount", true)
            form.setFocus("fullName")
          }
        },
      },
    )
  })

  // "Unknown user" is not a failure: it switches the form to account creation
  const showError = addMember.isError && !isUnknownUserError(addMember.error)

  return (
    <FormSheet open={open} onOpenChange={onOpenChange} dirty={form.formState.isDirty}>
      <FormSheetTrigger render={<Button />}>
        <UserPlusIcon data-icon="inline-start" />
        Añadir usuario
      </FormSheetTrigger>
      <FormSheetContent>
        <FormSheetHeader>
          <FormSheetTitle>Añadir usuario</FormSheetTitle>
          <FormSheetDescription>
            Da acceso a esta organización a una persona con su correo electrónico.
          </FormSheetDescription>
        </FormSheetHeader>
        <FormSheetForm onSubmit={onSubmit}>
          <FormSheetBody>
            <FieldGroup>
              {showError && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo añadir</AlertTitle>
                  <AlertDescription>
                    {getErrorMessage(addMember.error, {
                      409: "Esa persona ya pertenece a la organización.",
                      422: "Los datos introducidos no son válidos.",
                    })}
                  </AlertDescription>
                </Alert>
              )}
              <Controller
                name="email"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="member-email">Correo electrónico</FieldLabel>
                    <Input
                      {...field}
                      id="member-email"
                      type="email"
                      inputMode="email"
                      autoComplete="off"
                      autoFocus
                      placeholder="nombre@empresa.com"
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="role"
                control={form.control}
                render={({ field }) => (
                  <Field>
                    <FieldLabel htmlFor="member-role">Rol</FieldLabel>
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
              {createAccount && (
                <>
                  <Alert>
                    <InfoIcon />
                    <AlertTitle>No existe ninguna cuenta con ese correo</AlertTitle>
                    <AlertDescription>
                      Indica su nombre y una contraseña inicial para crearla. Compártela con esa
                      persona por un canal seguro.
                    </AlertDescription>
                  </Alert>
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
                          aria-invalid={fieldState.invalid}
                        />
                        {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                      </Field>
                    )}
                  />
                  {canCreateSuperadmin && (
                    <Controller
                      name="isSuperadmin"
                      control={form.control}
                      render={({ field }) => (
                        <Field orientation="horizontal">
                          <FieldContent>
                            <FieldLabel htmlFor="member-superadmin">Superadministrador</FieldLabel>
                            <FieldDescription>
                              Control total sobre todas las organizaciones de la plataforma. Solo otro
                              superadministrador puede editarlo después.
                            </FieldDescription>
                          </FieldContent>
                          <Switch
                            id="member-superadmin"
                            checked={field.value}
                            onCheckedChange={field.onChange}
                          />
                        </Field>
                      )}
                    />
                  )}
                  <Controller
                    name="password"
                    control={form.control}
                    render={({ field, fieldState }) => (
                      <Field data-invalid={fieldState.invalid}>
                        <FieldLabel htmlFor="member-password">Contraseña inicial</FieldLabel>
                        <Input
                          {...field}
                          id="member-password"
                          type="password"
                          autoComplete="new-password"
                          aria-invalid={fieldState.invalid}
                        />
                        {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                      </Field>
                    )}
                  />
                </>
              )}
            </FieldGroup>
          </FormSheetBody>
          <FormSheetFooter>
            <FormSheetClose render={<Button variant="outline" />}>Cancelar</FormSheetClose>
            <Button type="submit" disabled={addMember.isPending}>
              {addMember.isPending && <Spinner data-icon="inline-start" />}
              {createAccount ? "Crear cuenta y añadir" : "Añadir"}
            <SubmitShortcut />
            </Button>
          </FormSheetFooter>
        </FormSheetForm>
      </FormSheetContent>
    </FormSheet>
  )
}
