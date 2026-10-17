import { zodResolver } from "@hookform/resolvers/zod"
import { useNavigate } from "@tanstack/react-router"
import { WarningCircleIcon } from "@phosphor-icons/react"
import { Controller, useForm } from "react-hook-form"
import { z } from "zod"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { useLogin } from "@/hooks/queries/auth/use-login"
import { ApiError } from "@/lib/http/api-error"
import { cn } from "@/lib/utils"

const loginSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, "Introduce tu correo electrónico")
    .pipe(z.email("Introduce un correo electrónico válido")),
  password: z.string().min(1, "Introduce tu contraseña"),
})

type LoginFormValues = z.infer<typeof loginSchema>

function getLoginErrorMessage(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 401) return "Correo electrónico o contraseña incorrectos."
    if (error.status === 400) return "Tu cuenta está desactivada. Contacta con un administrador."
    if (error.status === 422) return "Los datos introducidos no son válidos."
    if (error.status >= 500) return "El servidor no está disponible en este momento. Inténtalo más tarde."
    return error.message
  }
  return "No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo."
}

interface LoginFormProps extends React.ComponentProps<"div"> {
  /** Internal path to go to after a successful login. */
  redirectTo: string
}

export function LoginForm({ className, redirectTo, ...props }: LoginFormProps) {
  const navigate = useNavigate()
  const login = useLogin()

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  })

  const onSubmit = form.handleSubmit((values) => {
    login.mutate(values, {
      onSuccess: () => {
        void navigate({ href: redirectTo, replace: true })
      },
      onError: () => {
        form.resetField("password")
        form.setFocus("password")
      },
    })
  })

  const isSubmitting = login.isPending || login.isSuccess

  return (
    <div className={cn("flex flex-col gap-6", className)} {...props}>
      <Card>
        <CardHeader className="text-center">
          <CardTitle className="text-xl">Iniciar sesión</CardTitle>
          <CardDescription>
            Introduce tu correo electrónico y contraseña para acceder
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} noValidate>
            <FieldGroup>
              {login.isError && (
                <Alert variant="destructive">
                  <WarningCircleIcon />
                  <AlertTitle>No se pudo iniciar sesión</AlertTitle>
                  <AlertDescription>{getLoginErrorMessage(login.error)}</AlertDescription>
                </Alert>
              )}
              <Controller
                name="email"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="login-email">Correo electrónico</FieldLabel>
                    <Input
                      {...field}
                      id="login-email"
                      type="email"
                      inputMode="email"
                      autoComplete="email"
                      autoFocus
                      placeholder="nombre@empresa.com"
                      readOnly={isSubmitting}
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Controller
                name="password"
                control={form.control}
                render={({ field, fieldState }) => (
                  <Field data-invalid={fieldState.invalid}>
                    <FieldLabel htmlFor="login-password">Contraseña</FieldLabel>
                    <Input
                      {...field}
                      id="login-password"
                      type="password"
                      autoComplete="current-password"
                      readOnly={isSubmitting}
                      aria-invalid={fieldState.invalid}
                    />
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Field>
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting && <Spinner data-icon="inline-start" />}
                  {isSubmitting ? "Entrando…" : "Entrar"}
                </Button>
              </Field>
            </FieldGroup>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
