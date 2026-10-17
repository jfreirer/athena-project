import { Link } from "@tanstack/react-router"
import { ShieldWarningIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"

interface ForbiddenProps {
  title?: string
  description?: string
}

/** "No access" state, for whole pages or sections the user is not allowed to see. */
export function Forbidden({
  title = "No tienes acceso a esta sección",
  description = "Tu rol no tiene permisos para ver este contenido. Si crees que es un error, contacta con un administrador de tu organización.",
}: ForbiddenProps) {
  return (
    <Empty>
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <ShieldWarningIcon />
        </EmptyMedia>
        <EmptyTitle>{title}</EmptyTitle>
        <EmptyDescription>{description}</EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        <Button variant="outline" nativeButton={false} render={<Link to="/" />}>
          Volver al inicio
        </Button>
      </EmptyContent>
    </Empty>
  )
}
