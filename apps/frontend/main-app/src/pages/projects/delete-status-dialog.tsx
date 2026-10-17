import { useState } from "react"
import { WarningCircleIcon } from "@phosphor-icons/react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import { getErrorMessage } from "@/lib/http/error-message"
import type { WorkflowStatus } from "@/services/workflows/workflows.types"
import { TaskStatusIcon } from "../tasks/task-badges"

interface DeleteStatusDialogProps {
  projectId: string
  open: boolean
  onOpenChange: (open: boolean) => void
  status?: WorkflowStatus
  /** Every status of the workflow (to pick where its tasks go). */
  statuses: WorkflowStatus[]
  onConfirm: (moveTasksTo: string | undefined) => void
  pending: boolean
  error: unknown
}

/** Confirms deleting a status; if it has tasks, asks where to move them. */
export function DeleteStatusDialog({
  open,
  onOpenChange,
  status,
  statuses,
  onConfirm,
  pending,
  error,
}: DeleteStatusDialogProps) {
  const others = statuses.filter((candidate) => candidate.id !== status?.id)
  const [target, setTarget] = useState("")
  const hasTasks = !!status?.taskCount
  const items = others.map((other) => ({
    value: other.id,
    label: (
      <span className="inline-flex items-center gap-2">
        <TaskStatusIcon category={other.category} />
        {other.name}
      </span>
    ),
  }))
  const selected = target || (others.find((other) => other.isInitial) ?? others[0])?.id || ""

  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        onOpenChange(next)
        if (!next) setTarget("")
      }}
    >
      <DialogContent>
        <DialogHeader>
          <DialogTitle>¿Eliminar el estado {status?.name}?</DialogTitle>
          <DialogDescription>
            También se eliminarán sus transiciones. Esta acción no se puede deshacer.
          </DialogDescription>
        </DialogHeader>
        {!!error && (
          <Alert variant="destructive">
            <WarningCircleIcon />
            <AlertTitle>No se pudo eliminar</AlertTitle>
            <AlertDescription>
              {getErrorMessage(error, {
                409: "Han entrado tareas en este estado mientras tanto. Inténtalo de nuevo.",
                422: "El estado de destino ya no existe. Recarga la página.",
              })}
            </AlertDescription>
          </Alert>
        )}
        {hasTasks && (
          <Field>
            <FieldLabel htmlFor="delete-status-target">
              Mover sus {status.taskCount === 1 ? "tarea" : `${status.taskCount} tareas`} a
            </FieldLabel>
            <Select items={items} value={selected} onValueChange={(value) => value && setTarget(value)}>
              <SelectTrigger id="delete-status-target" className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {items.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
            <FieldDescription>
              Se mueven directamente, sin comprobar las transiciones del flujo.
            </FieldDescription>
          </Field>
        )}
        <DialogFooter>
          <DialogClose render={<Button variant="outline" disabled={pending} />}>Cancelar</DialogClose>
          <Button
            variant="destructive"
            disabled={pending || (hasTasks && !selected)}
            onClick={() => onConfirm(hasTasks ? selected : undefined)}
          >
            {pending && <Spinner data-icon="inline-start" />}
            Eliminar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
