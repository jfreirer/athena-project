import { useState } from "react"
import {
  CheckCircleIcon,
  ChatCircleTextIcon,
  ClockCounterClockwiseIcon,
  ClockIcon,
  DotsThreeIcon,
  EyeSlashIcon,
  FileTextIcon,
  KanbanIcon,
  ListChecksIcon,
  MinusCircleIcon,
  ProhibitIcon,
  StackPlusIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { ConfirmDialog } from "@/components/confirm-dialog"
import { SortableTableHead } from "@/components/sortable-table-head"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { toast } from "@/components/ui/toast"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import {
  useExcludeFromIndex,
  useIncludeInIndex,
  useReindexItem,
} from "@/hooks/queries/indexing/use-indexing"
import type { ListSorting } from "@/hooks/use-list-search"
import { formatDateTime, formatNumber, formatRelative, plural } from "@/lib/format"
import { ItemScope } from "@/components/item-scope"
import { getIndexingErrorMessage } from "@/services/indexing/indexing.service"
import {
  ITEM_STATUS_LABELS,
  SOURCE_TYPE_NAMES,
  SOURCE_TYPE_SINGULAR,
} from "@/services/indexing/indexing.labels"
import type {
  IndexItem,
  IndexItemSortField,
  IndexItemStatus,
  IndexSourceType,
} from "@/services/indexing/indexing.types"

const STATUS_ICONS = {
  indexed: CheckCircleIcon,
  pending: ClockIcon,
  failed: WarningCircleIcon,
  not_indexed: MinusCircleIcon,
  excluded: ProhibitIcon,
} as const

const STATUS_VARIANTS = {
  indexed: "secondary",
  pending: "outline",
  failed: "destructive",
  not_indexed: "outline",
  excluded: "secondary",
} as const satisfies Record<IndexItemStatus, "secondary" | "outline" | "destructive">

const TYPE_ICONS = {
  project: KanbanIcon,
  task: ListChecksIcon,
  task_history: ClockCounterClockwiseIcon,
  comment: ChatCircleTextIcon,
  document: FileTextIcon,
} as const satisfies Record<IndexSourceType, unknown>

function TypeBadge({ type }: { type: IndexSourceType }) {
  const Icon = TYPE_ICONS[type]
  return (
    <Badge variant="secondary" className="gap-1">
      <Icon />
      {SOURCE_TYPE_NAMES[type]}
    </Badge>
  )
}

const EXCLUDED_BY_LABELS = { self: "", task: "por su tarea", project: "por su proyecto" } as const

function StatusBadge({ item }: { item: IndexItem }) {
  const Icon = STATUS_ICONS[item.status]
  const badge = (
    <Badge variant={STATUS_VARIANTS[item.status]} className="gap-1">
      <Icon />
      {ITEM_STATUS_LABELS[item.status]}
      {item.status === "excluded" && item.excludedBy && item.excludedBy !== "self" && (
        <span className="font-normal opacity-80">{EXCLUDED_BY_LABELS[item.excludedBy]}</span>
      )}
    </Badge>
  )
  if (!item.lastError) return badge
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="w-fit cursor-help" />}>{badge}</TooltipTrigger>
      <TooltipContent className="max-w-sm">
        <p className="break-words">{item.lastError}</p>
      </TooltipContent>
    </Tooltip>
  )
}

/** What excluding an item takes with it, for the confirmation. */
function exclusionConsequences(item: IndexItem) {
  switch (item.exclusionScope) {
    case "project":
      return "el proyecto con todas sus tareas, su historial, sus comentarios y sus documentos"
    case "task":
      return item.sourceType === "task_history"
        ? "la tarea de este historial, con su historial, sus comentarios y sus documentos"
        : "la tarea con su historial, sus comentarios y sus documentos"
    case "comment":
      return "el comentario"
    case "document":
      return "el documento"
  }
}

/** Identity of an item in a selection (an id is only unique within its type). */
export const itemKey = (item: Pick<IndexItem, "sourceType" | "id">) => `${item.sourceType}:${item.id}`

export function IndexItemsTable({
  items,
  selected,
  onToggle,
  onTogglePage,
  sorting,
}: {
  items: IndexItem[]
  /** Keys (`itemKey`) of the selected items, across pages. */
  selected: ReadonlySet<string>
  onToggle: (item: IndexItem) => void
  /** Selects the items of this page, or clears them if they all are selected already. */
  onTogglePage: (items: IndexItem[]) => void
  /** The column the list is sorted by (none while it is in its default order). */
  sorting: ListSorting<IndexItemSortField | "updated">
}) {
  const selectedOnPage = items.filter((item) => selected.has(itemKey(item))).length
  const allSelected = items.length > 0 && selectedOnPage === items.length
  const reindex = useReindexItem()
  const exclude = useExcludeFromIndex()
  const include = useIncludeInIndex()
  const [excluding, setExcluding] = useState<IndexItem | null>(null)

  const onReindex = (item: IndexItem) =>
    reindex.mutate(
      { sourceType: item.sourceType, itemId: item.id },
      {
        onSuccess: (queued) =>
          toast.add({
            type: "success",
            title: queued > 0 ? "Reindexación en cola" : "Ya estaba en cola",
          }),
      },
    )

  const onInclude = (item: IndexItem) =>
    include.mutate(
      { scope: item.exclusionScope, sourceId: item.id },
      {
        onSuccess: (queued) =>
          toast.add({
            type: "success",
            title: "Vuelve a estar incluido",
            description: `${plural(queued, "elemento", "elementos")} en cola para indexar.`,
          }),
      },
    )

  const confirmExclude = () => {
    if (!excluding) return
    exclude.mutate(
      { scope: excluding.exclusionScope, sourceId: excluding.id },
      {
        onSuccess: () => {
          toast.add({ type: "success", title: "Excluido del índice" })
          setExcluding(null)
        },
        onError: (error) =>
          toast.add({
            type: "error",
            title: "No se pudo excluir",
            description: getIndexingErrorMessage(error),
          }),
      },
    )
  }

  return (
    <>
      <div className="overflow-hidden">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-10">
                <Checkbox
                  checked={allSelected}
                  indeterminate={selectedOnPage > 0 && !allSelected}
                  onCheckedChange={() => onTogglePage(items)}
                  aria-label="Seleccionar todos los elementos de la página"
                />
              </TableHead>
              <SortableTableHead field="type" sorting={sorting} className="hidden @xl/main:table-cell">
                Tipo
              </SortableTableHead>
              <SortableTableHead field="title" sorting={sorting}>
                Elemento
              </SortableTableHead>
              <SortableTableHead field="scope" sorting={sorting} className="hidden @2xl/main:table-cell">
                Ámbito
              </SortableTableHead>
              <SortableTableHead field="status" sorting={sorting}>
                Estado
              </SortableTableHead>
              <SortableTableHead
                field="chunks"
                sorting={sorting}
                firstOrder="desc"
                align="right"
                className="hidden @3xl/main:table-cell"
              >
                Fragmentos
              </SortableTableHead>
              <SortableTableHead
                field="indexed_at"
                sorting={sorting}
                firstOrder="desc"
                className="hidden @4xl/main:table-cell"
              >
                Última indexación
              </SortableTableHead>
              <TableHead className="w-10">
                <span className="sr-only">Acciones</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((item) => {
              const canInclude = item.status === "excluded" && item.excludedBy === "self"
              return (
                <TableRow
                  key={itemKey(item)}
                  data-state={selected.has(itemKey(item)) ? "selected" : undefined}
                >
                  <TableCell>
                    <Checkbox
                      checked={selected.has(itemKey(item))}
                      onCheckedChange={() => onToggle(item)}
                      aria-label={`Seleccionar ${item.title}`}
                    />
                  </TableCell>
                  <TableCell className="hidden @xl/main:table-cell">
                    <TypeBadge type={item.sourceType} />
                  </TableCell>
                  <TableCell className="max-w-0 min-w-40">
                    <span className="block truncate font-medium" title={item.title}>
                      {item.title}
                    </span>
                  </TableCell>
                  <TableCell className="hidden @2xl/main:table-cell">
                    <ItemScope
                      projectKey={item.projectKey}
                      taskIdentifier={item.taskIdentifier}
                      projectName={item.subtitle}
                      isDocument={item.sourceType === "document"}
                    />
                  </TableCell>
                  <TableCell>
                    <StatusBadge item={item} />
                  </TableCell>
                  <TableCell className="hidden text-right tabular-nums @3xl/main:table-cell">
                    {item.chunkCount > 0 ? formatNumber(item.chunkCount) : "—"}
                  </TableCell>
                  <TableCell className="hidden text-muted-foreground @4xl/main:table-cell">
                    {item.indexedAt ? (
                      <time dateTime={item.indexedAt} title={formatDateTime(item.indexedAt)}>
                        {formatRelative(item.indexedAt)}
                      </time>
                    ) : (
                      "—"
                    )}
                  </TableCell>
                  <TableCell>
                    <DropdownMenu>
                      <DropdownMenuTrigger
                        render={
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            aria-label={`Acciones de ${item.title}`}
                          />
                        }
                      >
                        <DotsThreeIcon />
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end" className="w-fit">
                        <DropdownMenuItem
                          disabled={item.status === "excluded" || item.status === "pending"}
                          onClick={() => onReindex(item)}
                        >
                          <StackPlusIcon />
                          Reindexar
                        </DropdownMenuItem>
                        <DropdownMenuSeparator />
                        {canInclude ? (
                          <DropdownMenuItem onClick={() => onInclude(item)}>
                            <CheckCircleIcon />
                            Volver a incluir
                          </DropdownMenuItem>
                        ) : (
                          <DropdownMenuItem
                            variant="destructive"
                            disabled={item.status === "excluded"}
                            onClick={() => setExcluding(item)}
                          >
                            <EyeSlashIcon />
                            {item.sourceType === "task_history" ? "Excluir la tarea" : "Excluir del índice"}
                          </DropdownMenuItem>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
      </div>

      <ConfirmDialog
        open={excluding !== null}
        onOpenChange={(open) => !open && setExcluding(null)}
        title={excluding ? `¿Excluir ${SOURCE_TYPE_SINGULAR[excluding.sourceType]} del índice?` : ""}
        description={
          excluding && (
            <>
              Se excluirá {exclusionConsequences(excluding)}. Dejará de aparecer en la búsqueda y en las
              respuestas del agente, y se borrarán sus fragmentos del índice. Puedes volver a
              incluirlo cuando quieras.
            </>
          )
        }
        confirmLabel="Excluir"
        pending={exclude.isPending}
        onConfirm={confirmExclude}
      />
    </>
  )
}
