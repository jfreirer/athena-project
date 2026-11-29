import { WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Skeleton } from "@/components/ui/skeleton"
import { getErrorMessage } from "@/lib/http/error-message"

export function PanelSkeleton() {
  return <Skeleton className="h-72 rounded-xl" />
}

export function PanelError({ error }: { error: unknown }) {
  return (
    <Alert variant="destructive">
      <WarningCircleIcon />
      <AlertTitle>No se pudo cargar el análisis</AlertTitle>
      <AlertDescription>{getErrorMessage(error)}</AlertDescription>
    </Alert>
  )
}
