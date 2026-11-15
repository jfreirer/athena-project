import { zodResolver } from "@hookform/resolvers/zod"
import { useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import {
  EnvelopeSimpleIcon,
  EyeIcon,
  EyeSlashIcon,
  LockKeyIcon,
  SignInIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"
import { Controller, useForm } from "react-hook-form"
import { z } from "zod"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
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
  const [showPassword, setShowPassword] = useState(false)

  const form = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
  })

  const submit = form.handleSubmit((values) => {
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

  /**
   * Browsers (and password managers) can fill the fields without telling React until the user
   * clicks somewhere, so the form state may still be empty. Take what the fields really hold.
   */
  const onSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    const data = new FormData(event.currentTarget)
    for (const name of ["email", "password"] as const) {
      const value = data.get(name)
      if (typeof value === "string" && value !== form.getValues(name)) form.setValue(name, value)
    }
    return submit(event)
  }

  const isSubmitting = login.isPending || login.isSuccess

  /**
   * Enter submits the form ourselves instead of leaving it to the browser's implicit
   * submission, which an extension, the password manager or the autofill popup can cancel
   * (nothing happens then, with no error).
   */
  const onKeyDown = (event: React.KeyboardEvent<HTMLFormElement>) => {
    if (event.key !== "Enter" || event.nativeEvent.isComposing) return
    // The buttons keep their own behaviour (Enter on "Entrar" is a click on it)
    if (event.target instanceof HTMLButtonElement) return
    event.preventDefault()
    if (!isSubmitting) event.currentTarget.requestSubmit()
  }

  return (
    <div className={cn("flex flex-col gap-6", className)} {...props}>
      <Card className="overflow-hidden p-0">
        <CardContent className="grid p-0 md:grid-cols-2">
          <form onSubmit={onSubmit} onKeyDown={onKeyDown} noValidate className="flex flex-col justify-center p-6 md:p-8">
            <FieldGroup>
              <div className="flex flex-col items-center gap-2 text-center">
                <h1 className="text-3xl font-bold tracking-tight">Athena</h1>
                <p className="text-balance text-muted-foreground">
                  Inicia sesión con tu correo electrónico y contraseña
                </p>
              </div>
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
                    <InputGroup className="h-9">
                      <InputGroupAddon>
                        <EnvelopeSimpleIcon />
                      </InputGroupAddon>
                      <InputGroupInput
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
                    </InputGroup>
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
                    <InputGroup className="h-9">
                      <InputGroupAddon>
                        <LockKeyIcon />
                      </InputGroupAddon>
                      <InputGroupInput
                        {...field}
                        id="login-password"
                        type={showPassword ? "text" : "password"}
                        autoComplete="current-password"
                        readOnly={isSubmitting}
                        aria-invalid={fieldState.invalid}
                      />
                      <InputGroupAddon align="inline-end">
                        <InputGroupButton
                          size="icon-xs"
                          aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}
                          aria-pressed={showPassword}
                          onClick={() => setShowPassword((visible) => !visible)}
                        >
                          {showPassword ? <EyeSlashIcon /> : <EyeIcon />}
                        </InputGroupButton>
                      </InputGroupAddon>
                    </InputGroup>
                    {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                  </Field>
                )}
              />
              <Field>
                <Button type="submit" size="lg" className="h-9" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <Spinner data-icon="inline-start" />
                  ) : (
                    <SignInIcon data-icon="inline-start" />
                  )}
                  {isSubmitting ? "Entrando…" : "Iniciar sesión"}
                </Button>
              </Field>
            </FieldGroup>
          </form>
          {/* Square at least (the spacer), and as tall as the form when that is taller */}
          <div className="relative hidden bg-card md:block">
            <div className="aspect-square" />
            <img
              src="/max_athena.jpeg"
              alt="Athena: casco espartano, búho y rama de olivo"
              className="absolute inset-0 size-full object-cover select-none"
              draggable={false}
            />
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
