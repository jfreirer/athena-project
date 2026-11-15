import { useState, type FormEvent } from "react"
import { KeyIcon, WarningCircleIcon } from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { Forbidden } from "@/components/forbidden"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { Switch } from "@/components/ui/switch"
import { toast } from "@/components/ui/toast"
import { useSettings, useUpdateSettings } from "@/hooks/queries/settings/use-settings"
import { formatDateTime } from "@/lib/format"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import { getSettingsErrorMessage } from "@/services/settings/settings.service"
import type { Settings } from "@/services/settings/settings.types"

const MIN_KEY_LENGTH = 10

function KeyStatus({ googleApiKey }: { googleApiKey: Settings["googleApiKey"] }) {
  if (!googleApiKey.configured) {
    return <Badge variant="destructive">Sin configurar</Badge>
  }
  return (
    <span className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
      <Badge variant="secondary">Configurada</Badge>
      {googleApiKey.hint && <code className="font-mono">{googleApiKey.hint}</code>}
      <span>
        {googleApiKey.source === "database"
          ? "Guardada en la aplicación"
          : "Procede de la variable de entorno GOOGLE_API_KEY"}
      </span>
    </span>
  )
}

/**
 * General settings of the application: the Google API key used to index and query with the
 * models, and whether indexing is automatic. Platform superadmin only.
 */
export function SettingsPage() {
  const settings = useSettings()

  return (
    <div className="@container/main flex flex-1 flex-col gap-4 p-4 pt-0">
      <div className="flex max-w-2xl flex-col gap-1">
        <h1 className="text-xl font-semibold">Configuración</h1>
        <p className="text-sm text-muted-foreground">
          Ajustes generales de la aplicación. Afectan a todas las organizaciones.
        </p>
      </div>

      {settings.isPending ? (
        <Skeleton className="h-96 max-w-2xl rounded-xl" />
      ) : settings.isError ? (
        isForbidden(settings.error) ? (
          <Forbidden description="Solo el superadministrador de la plataforma puede ver y cambiar la configuración." />
        ) : (
          <Alert variant="destructive" className="max-w-2xl">
            <WarningCircleIcon />
            <AlertTitle>No se pudo cargar la configuración</AlertTitle>
            <AlertDescription className="flex flex-col items-start gap-2">
              {getErrorMessage(settings.error)}
              <Button variant="outline" size="sm" onClick={() => void settings.refetch()}>
                Reintentar
              </Button>
            </AlertDescription>
          </Alert>
        )
      ) : (
        <SettingsForm settings={settings.data} />
      )}
    </div>
  )
}

function SettingsForm({ settings }: { settings: Settings }) {
  const update = useUpdateSettings()
  const [apiKey, setApiKey] = useState("")
  const [autoIndexing, setAutoIndexing] = useState(settings.autoIndexing)
  const [removing, setRemoving] = useState(false)
  const [confirmingAuto, setConfirmingAuto] = useState(false)

  const key = apiKey.trim()
  const keyInvalid = key.length > 0 && key.length < MIN_KEY_LENGTH
  const dirty = key.length > 0 || autoIndexing !== settings.autoIndexing
  const hasStoredKey = settings.googleApiKey.source === "database"

  const turningOnAuto = autoIndexing && !settings.autoIndexing

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!dirty || keyInvalid) return
    // Turning automatic indexing on spends Gemini quota on its own: ask first
    if (turningOnAuto) {
      setConfirmingAuto(true)
      return
    }
    save()
  }

  const save = () =>
    update.mutate(
      {
        ...(key ? { googleApiKey: key } : {}),
        ...(autoIndexing !== settings.autoIndexing ? { autoIndexing } : {}),
      },
      {
        onSuccess: (saved) => {
          setApiKey("")
          setAutoIndexing(saved.autoIndexing)
          toast.add({ type: "success", title: "Configuración guardada" })
        },
        onSettled: () => setConfirmingAuto(false),
      },
    )

  const onRemoveKey = () =>
    update.mutate(
      { googleApiKey: null },
      {
        onSuccess: () => toast.add({ type: "success", title: "Clave eliminada" }),
        onSettled: () => setRemoving(false),
      },
    )

  return (
    <>
      <form onSubmit={onSubmit} noValidate className="max-w-2xl">
        <Card>
          <CardHeader>
            <CardTitle>Indexación e IA</CardTitle>
            <CardDescription>
              Clave de Google para generar embeddings y consultar los modelos, y comportamiento de la
              indexación.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <FieldGroup>
              <Field data-invalid={keyInvalid}>
                <FieldLabel htmlFor="google-api-key">API key de Google</FieldLabel>
                <KeyStatus googleApiKey={settings.googleApiKey} />
                <Input
                  id="google-api-key"
                  type="password"
                  autoComplete="off"
                  spellCheck={false}
                  value={apiKey}
                  onChange={(event) => setApiKey(event.target.value)}
                  placeholder={
                    settings.googleApiKey.configured
                      ? "Pega una clave nueva para sustituirla"
                      : "Pega aquí tu clave de la API de Gemini"
                  }
                  aria-invalid={keyInvalid}
                  disabled={update.isPending}
                />
                {keyInvalid ? (
                  <FieldError>La clave parece demasiado corta.</FieldError>
                ) : (
                  <FieldDescription>
                    Se usa para indexar el contenido (embeddings) y para las respuestas del agente. Se
                    guarda cifrada y no se vuelve a mostrar. Déjalo vacío para mantener la actual.
                  </FieldDescription>
                )}
                {hasStoredKey && (
                  <div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => setRemoving(true)}
                      disabled={update.isPending}
                    >
                      <KeyIcon data-icon="inline-start" />
                      Quitar la clave guardada
                    </Button>
                  </div>
                )}
              </Field>

              <Field orientation="horizontal">
                <FieldContent>
                  <FieldLabel htmlFor="auto-indexing">Indexación automática</FieldLabel>
                  <FieldDescription>
                    Activada, los proyectos, tareas, comentarios y documentos nuevos o modificados se
                    indexan solos, con el consumo de cuota de Gemini que eso supone. Desactivada, solo se
                    indexa lo que un administrador pide desde la pantalla Indexación (las versiones nuevas
                    de documentos ya indexados se siguen actualizando).
                  </FieldDescription>
                </FieldContent>
                <Switch
                  id="auto-indexing"
                  checked={autoIndexing}
                  onCheckedChange={setAutoIndexing}
                  disabled={update.isPending}
                />
              </Field>
            </FieldGroup>

            {update.isError && (
              <Alert variant="destructive" className="mt-4">
                <WarningCircleIcon />
                <AlertDescription>{getSettingsErrorMessage(update.error)}</AlertDescription>
              </Alert>
            )}
          </CardContent>
          <CardFooter className="justify-between gap-4">
            <span className="text-xs text-muted-foreground">
              {settings.updatedAt
                ? `Última modificación: ${formatDateTime(settings.updatedAt)}${
                    settings.updatedBy ? ` por ${settings.updatedBy}` : ""
                  }`
                : "Todavía no se ha guardado ningún cambio."}
            </span>
            <Button type="submit" disabled={!dirty || keyInvalid || update.isPending}>
              {update.isPending && <Spinner data-icon="inline-start" />}
              Guardar
            </Button>
          </CardFooter>
        </Card>
      </form>

      <ConfirmDialog
        open={confirmingAuto}
        onOpenChange={setConfirmingAuto}
        variant="default"
        title="¿Activar la indexación automática?"
        description="A partir de ahora los proyectos, tareas, comentarios y documentos nuevos o modificados de todas las organizaciones se indexarán solos, y se pondrá al día todo lo acumulado desde la última vez, lo que puede encolar muchos elementos de golpe. Generará embeddings con Gemini y consumirá cuota de la clave configurada. Puedes desactivarla cuando quieras."
        confirmLabel="Activar"
        pending={update.isPending}
        onConfirm={save}
      />

      <ConfirmDialog
        open={removing}
        onOpenChange={setRemoving}
        title="¿Quitar la clave guardada?"
        description={
          settings.googleApiKey.source === "database"
            ? "Se borrará la clave guardada en la aplicación y se volverá a usar la variable de entorno GOOGLE_API_KEY, si existe. Sin ninguna clave la indexación y el agente dejarán de funcionar."
            : ""
        }
        confirmLabel="Quitar clave"
        pending={update.isPending}
        onConfirm={onRemoveKey}
      />
    </>
  )
}
