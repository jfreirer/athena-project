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
import { getErrorMessage } from "@/lib/http/error-message"
import type { User } from "@/services/auth/auth.types"

const detailsSchema = z.object({
  fullName: z.string().trim().max(255, "Máximo 255 caracteres"),
})

type DetailsValues = z.infer<typeof detailsSchema>

/** Name shown to the rest of the organization. */
export function ProfileDetailsCard({ user }: { user: User }) {
  const updateProfile = useUpdateProfile()
  const form = useForm<DetailsValues>({
    resolver: zodResolver(detailsSchema),
    mode: "onTouched",
    defaultValues: { fullName: user.fullName ?? "" },
  })

  // Keep the form in sync when the user changes elsewhere (e.g. after saving)
  const { reset } = form
  useEffect(() => reset({ fullName: user.fullName ?? "" }), [user.fullName, reset])

  const onSubmit = form.handleSubmit(({ fullName }) =>
    updateProfile.mutate(
      { fullName: fullName || null },
      { onSuccess: () => toast.add({ type: "success", title: "Datos actualizados" }) },
    ),
  )

  return (
    <Card variant="flat">
      <form onSubmit={onSubmit} noValidate className="contents">
        <CardHeader>
          <CardTitle>Datos personales</CardTitle>
          <CardDescription>Así te verán el resto de personas de tus organizaciones.</CardDescription>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            {updateProfile.isError && (
              <Alert variant="destructive">
                <WarningCircleIcon />
                <AlertTitle>No se pudieron guardar los cambios</AlertTitle>
                <AlertDescription>{getErrorMessage(updateProfile.error)}</AlertDescription>
              </Alert>
            )}
            <Controller
              name="fullName"
              control={form.control}
              render={({ field, fieldState }) => (
                <Field data-invalid={fieldState.invalid}>
                  <FieldLabel htmlFor="profile-full-name">Nombre completo</FieldLabel>
                  <Input
                    {...field}
                    id="profile-full-name"
                    autoComplete="name"
                    aria-invalid={fieldState.invalid}
                  />
                  <FieldDescription>Si lo dejas vacío se mostrará tu correo.</FieldDescription>
                  {fieldState.invalid && <FieldError errors={[fieldState.error]} />}
                </Field>
              )}
            />
          </FieldGroup>
        </CardContent>
        <CardFooter className="justify-end">
          <Button type="submit" disabled={!form.formState.isDirty || updateProfile.isPending}>
            {updateProfile.isPending && <Spinner data-icon="inline-start" />}
            Guardar
          </Button>
        </CardFooter>
      </form>
    </Card>
  )
}
