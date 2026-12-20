import { useEffect } from "react"
import { zodResolver } from "@hookform/resolvers/zod"
import { WarningCircleIcon } from "@phosphor-icons/react"
import { Controller, useForm } from "react-hook-form"
import { z } from "zod"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import { useUpdateProfile } from "@/hooks/queries/auth/use-profile-mutations"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage } from "@/lib/http/error-message"
import type { User } from "@/services/auth/auth.types"

const emailSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, "Introduce el correo electrónico")
    .pipe(z.email("Introduce un correo electrónico válido")),
  currentPassword: z.string().min(1, "Introduce tu contraseña actual"),
})

type EmailValues = z.infer<typeof emailSchema>

/** The login identifier: changing it requires the current password. */
export function EmailCard({ user }: { user: User }) {
  const updateProfile = useUpdateProfile()
  const form = useForm<EmailValues>({
    resolver: zodResolver(emailSchema),
    mode: "onTouched",
    defaultValues: { email: user.email, currentPassword: "" },
  })

  const { reset } = form
  useEffect(() => reset({ email: user.email, currentPassword: "" }), [user.email, reset])

  const onSubmit = form.handleSubmit(({ email, currentPassword }) => {
    if (email.toLowerCase() === user.email) {
      form.setError("email", { message: "Es tu correo actual" })
      return
    }
    updateProfile.mutate(
      { email, currentPassword },
      {
        onSuccess: (updated) =>
          toast.add({
            type: "success",
            title: "Correo actualizado",
            description: `A partir de ahora inicia sesión con ${updated.email}.`,
          }),
        onError: (error) => {
          // Wrong password: point at the field instead of a generic alert
          if (error instanceof ApiError && error.status === 400) {
            form.setError("currentPassword", { message: "La contraseña no es correcta" })
          } else if (error instanceof ApiError && error.status === 409) {
            form.setError("email", { message: "Ese correo ya lo usa otra cuenta" })
          }
          form.resetField("currentPassword", { keepError: true })
        },
      },
    )
  })

  const fieldError =
    updateProfile.error instanceof ApiError && [400, 409].includes(updateProfile.error.status)

  return (
    <Card variant="flat">
      <form onSubmit={onSubmit} noValidate className="contents">
        <CardHeader>
          <CardTitle>Correo electrónico</CardTitle>
          <CardDescription>Es el que usas para iniciar sesión.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            {updateProfile.isError && !fieldError && (
              <Alert variant="destructive">
                <WarningCircleIcon />
                <AlertTitle>No se pudo cambiar el correo</AlertTitle>
                <AlertDescription>
                  {getErrorMessage(updateProfile.error, {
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
                  <FieldLabel htmlFor="profile-email">Correo electrónico</FieldLabel>
                  <Input
                    {...field}
                    id="profile-email"
                    type="email"
                    inputMode="email"
                    autoComplete="email"
                    aria-invalid={fieldState.invalid}
                  />
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
            <Controller
              name="currentPassword"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel htmlFor="profile-email-password">Contraseña actual</FieldLabel>
                  <Input
                    {...field}
                    id="profile-email-password"
                    type="password"
                    autoComplete="current-password"
                    aria-invalid={fieldState.invalid}
                  />
                  <FieldDescription>Para confirmar que eres tú.</FieldDescription>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
          </FieldGroup>
        </CardContent>
        <CardFooter className="justify-end">
          <Button type="submit" disabled={updateProfile.isPending}>
            {updateProfile.isPending && <Spinner data-icon="inline-start" />}
            Cambiar correo
          </Button>
        </CardFooter>
      </form>
    </Card>
  )
}
