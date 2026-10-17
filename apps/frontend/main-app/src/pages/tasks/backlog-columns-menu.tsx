import { ArrowCounterClockwiseIcon, SlidersHorizontalIcon } from "@phosphor-icons/react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { BACKLOG_COLUMNS, type BacklogColumn, type BacklogColumns } from "./backlog-columns"

interface BacklogColumnsMenuProps {
  columns: BacklogColumns
  /** A column was hidden (e.g. to stop sorting by it). */
  onHide?: (id: BacklogColumn) => void
}

/** "Columnas" button: choose which columns of the backlog table are shown. */
export function BacklogColumnsMenu({ columns, onHide }: BacklogColumnsMenuProps) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="outline" />}>
        <SlidersHorizontalIcon data-icon="inline-start" />
        Columnas
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-fit min-w-48">
        <DropdownMenuGroup>
          <DropdownMenuLabel>Columnas visibles</DropdownMenuLabel>
          {BACKLOG_COLUMNS.map((column) => (
            <DropdownMenuCheckboxItem
              key={column.id}
              checked={columns.visible.has(column.id)}
              // Keep the menu open to toggle several columns
              closeOnClick={false}
              onCheckedChange={(checked) => {
                columns.toggle(column.id, checked)
                if (!checked) onHide?.(column.id)
              }}
            >
              {column.label}
            </DropdownMenuCheckboxItem>
          ))}
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuGroup>
          <DropdownMenuItem disabled={columns.isDefault} onClick={columns.reset}>
            <ArrowCounterClockwiseIcon />
            Restablecer
          </DropdownMenuItem>
        </DropdownMenuGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
