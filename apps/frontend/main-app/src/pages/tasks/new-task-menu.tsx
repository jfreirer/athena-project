import { CaretDownIcon, PlusIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { TASK_TYPE_LABELS } from "@/services/tasks/tasks.mappers"
import type { TaskType } from "@/services/tasks/tasks.types"
import { TaskTypeIcon } from "./task-badges"

type CreatableType = Exclude<TaskType, "subtask">

const OPTIONS: { type: CreatableType; description: string }[] = [
  { type: "task", description: "Una unidad de trabajo" },
  { type: "bug", description: "Un defecto que hay que corregir" },
  { type: "epic", description: "Agrupa tareas y bugs" },
]

/** "Nuevo" button that opens a menu to choose what to create: a task, a bug or an epic. */
export function NewTaskMenu({ onSelect }: { onSelect: (type: CreatableType) => void }) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button />}>
        <PlusIcon data-icon="inline-start" />
        Nuevo
        <CaretDownIcon data-icon="inline-end" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-fit min-w-56">
        <DropdownMenuGroup>
          {OPTIONS.map(({ type, description }) => (
            <DropdownMenuItem key={type} onClick={() => onSelect(type)}>
              <TaskTypeIcon type={type} />
              <div className="flex flex-col">
                <span className="font-medium">{TASK_TYPE_LABELS[type]}</span>
                <span className="text-muted-foreground">{description}</span>
              </div>
            </DropdownMenuItem>
          ))}
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
