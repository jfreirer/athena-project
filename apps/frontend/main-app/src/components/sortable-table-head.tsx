import type { ReactNode } from "react"
import { ArrowDownIcon, ArrowUpIcon, ArrowsDownUpIcon } from "@phosphor-icons/react"

import { TableHead } from "@/components/ui/table"
import type { ListSorting } from "@/hooks/use-list-search"
import type { SortOrder } from "@/lib/http/pagination"
import { cn } from "@/lib/utils"

interface SortableTableHeadProps<S extends string> {
  field: S
  sorting: ListSorting<S>
  children: ReactNode
  /** Order of the first click (e.g. `desc` for counts and dates: biggest/newest first). */
  firstOrder?: SortOrder
  align?: "left" | "right"
  className?: string
}

/** A column header that sorts the list by `field` (click again to flip the order). */
export function SortableTableHead<S extends string>({
  field,
  sorting,
  children,
  firstOrder = "asc",
  align = "left",
  className,
}: SortableTableHeadProps<S>) {
  const active = sorting.field === field
  const Icon = !active ? ArrowsDownUpIcon : sorting.order === "asc" ? ArrowUpIcon : ArrowDownIcon

  return (
    <TableHead
      aria-sort={active ? (sorting.order === "asc" ? "ascending" : "descending") : "none"}
      className={cn(align === "right" && "text-right", className)}
    >
      <button
        type="button"
        onClick={() => sorting.toggle(field, firstOrder)}
        className={cn(
          "-mx-1 inline-flex items-center gap-1 rounded-full px-1 py-0.5 outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring/30",
          align === "right" && "flex-row-reverse",
          active ? "text-foreground" : "text-muted-foreground",
        )}
      >
        {children}
        <Icon
          className={cn("size-3.5 shrink-0", !active && "opacity-50")}
          aria-hidden
        />
      </button>
    </TableHead>
  )
}
