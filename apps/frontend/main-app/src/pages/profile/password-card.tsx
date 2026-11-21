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
import { useChangePassword } from "@/hooks/queries/auth/use-profile-mutations"
import { ApiError } from "@/lib/http/api-error"
import { getErrorMessage } from "@/lib/http/error-message"

// Same limits as PasswordChange in the domain API
const passwordSchema = z
  .object({
    currentPassword: z.string().min(1, "Introduce tu contraseña actual"),
    newPassword: z
      .string()
      .min(8, "Mínimo 8 caracteres")
      .max(128, "Máximo 128 caracteres"),
    confirmPassword: z.string(),
  })
  .refine((values) => values.newPassword === values.confirmPassword, {
    path: ["confirmPassword"],
    message: "Las contraseñas no coinciden",
  })
  .refine((values) => values.newPassword !== values.currentPassword, {
    path: ["newPassword"],
    message: "Debe ser distinta de la actual",
  })

type PasswordValues = z.infer<typeof passwordSchema>

const EMPTY: PasswordValues = { currentPassword: "", newPassword: "", confirmPassword: "" }

const FIELDS = [
  { name: "currentPassword", label: "Contraseña actual", autoComplete: "current-password" },
  {
    name: "newPassword",
    label: "Nueva contraseña",
    autoComplete: "new-password",
    description: "Al menos 8 caracteres.",
  },
  { name: "confirmPassword", label: "Repite la nueva contraseña", autoComplete: "new-password" },
] as const

export function PasswordCard() {
  const changePassword = useChangePassword()
  const form = useForm<PasswordValues>({
    resolver: zodResolver(passwordSchema),
    mode: "onTouched",
    defaultValues: EMPTY,
  })

  const onSubmit = form.handleSubmit(({ currentPassword, newPassword }) =>
    changePassword.mutate(
      { currentPassword, newPassword },
      {
        onSuccess: () => {
          form.reset(EMPTY)
          toast.add({
            type: "success",
            title: "Contraseña cambiada",
            description: "Úsala la próxima vez que inicies sesión.",
          })
        },
        onError: (error) => {
          if (error instanceof ApiError && error.status === 400) {
            form.setError("currentPassword", { message: "La contraseña no es correcta" })
          }
          form.resetField("currentPassword", { keepError: true })
        },
      },
    ),
  )

  const wrongPassword = changePassword.error instanceof ApiError && changePassword.error.status === 400

  return (
    <Card variant="flat">
      <form onSubmit={onSubmit} noValidate className="contents">
        <CardHeader>
          <CardTitle>Contraseña</CardTitle>
          <CardDescription>Cambia la contraseña con la que inicias sesión.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            {changePassword.isError && !wrongPassword && (
              <Alert variant="destructive">
                <WarningCircleIcon />
                <AlertTitle>No se pudo cambiar la contraseña</AlertTitle>
                <AlertDescription>
                  {getErrorMessage(changePassword.error, {
                    422: "La nueva contraseña no es válida.",
                  })}
                </AlertDescription>
              </Alert>
            )}
            {FIELDS.map((input) => (
              <Controller
                key={input.name}
                name={input.name}
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor={`profile-${input.name}`}>{input.label}</FieldLabel>
                    <Input
                      {...field}
                      id={`profile-${input.name}`}
                      type="password"
                      autoComplete={input.autoComplete}
                      aria-invalid={fieldState.invalid}
                    />
                    {"description" in input && <FieldDescription>{input.description}</FieldDescription>}
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
            ))}
          </FieldGroup>
        </CardContent>
        <CardFooter className="justify-end">
          <Button type="submit" disabled={changePassword.isPending}>
            {changePassword.isPending && <Spinner data-icon="inline-start" />}
            Cambiar contraseña
          </Button>
        </CardFooter>
      </form>
    </Card>
  )
}
