import { useEffect, useRef, useState } from "react"
import { useNavigate, useSearch } from "@tanstack/react-router"
import {
  StackPlusIcon,
  CaretDownIcon,
  DatabaseIcon,
  WarningCircleIcon,
} from "@phosphor-icons/react"

import { PageHeader } from "@/components/page-header"
import { ConfirmDialog } from "@/components/confirm-dialog"
import { Forbidden } from "@/components/forbidden"
import { ListPagination } from "@/components/list-pagination"
import { ListSearchInput } from "@/components/list-search-input"
import { NoSearchResults } from "@/components/no-search-results"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Skeleton } from "@/components/ui/skeleton"
import { Spinner } from "@/components/ui/spinner"
import { toast } from "@/components/ui/toast"
import {
  useIndexItems,
  useIndexOverview,
  useReindexMany,
  useReindexPending,
} from "@/hooks/queries/indexing/use-indexing"
import { useActiveOrganizationId } from "@/hooks/use-active-organization-id"
import { useClampPage, useListSearch, useListSorting } from "@/hooks/use-list-search"
import { formatRelative, plural } from "@/lib/format"
import { getErrorMessage, isForbidden } from "@/lib/http/error-message"
import type { ListSearch } from "@/lib/list-search"
import {
  ITEM_STATUS_LABELS,
  ITEM_STATUSES,
  SOURCE_TYPE_LABELS,
  SOURCE_TYPES,
} from "@/services/indexing/indexing.labels"
import type {
  IndexItem,
  IndexItemSortField,
  IndexItemStatus,
  IndexSourceType,
} from "@/services/indexing/indexing.types"
import { IndexItemsTable, itemKey } from "./index-items-table"
import { IndexIssuesChart } from "./index-issues-chart"
import { IndexRadialChart } from "./index-radial-chart"

export interface IndexingSearch extends ListSearch {
  /** Type of content listed (every type when omitted). */
  type?: IndexSourceType
  status?: IndexItemStatus
}

/** Path and id of the route (the route file imports this page, so it cannot be imported here). */
const ROUTE_PATH = "/indexing/"
const ROUTE_ID = "/_authenticated/indexing/"
/** A queue this long without any job finished means nobody is working it. */
const STALE_WORKER_MS = 5 * 60 * 1000

const TYPE_ITEMS = [
  { value: "all", label: "Todos los tipos" },
  ...SOURCE_TYPES.map((type) => ({ value: type, label: SOURCE_TYPE_LABELS[type] })),
]

const STATUS_ITEMS = [
  { value: "all", label: "Todos los estados" },
  ...ITEM_STATUSES.map((status) => ({ value: status, label: ITEM_STATUS_LABELS[status] })),
]

/**
 * What the organization has indexed (what search and the agent can use) and what not,
 * with the controls over it: reindex and exclude. Organization admins only.
 */
export function IndexingPage() {
  const organizationId = useActiveOrganizationId()
  const navigate = useNavigate({ from: ROUTE_PATH })
  const { page, pageSize, query, setPage, setPageSize } = useListSearch()
  // No column is the default: without a sort the most recently changed come first
  const sorting = useListSorting<IndexItemSortField | "updated">("updated")
  const search: IndexingSearch = useSearch({ from: ROUTE_ID })
  const sourceType = search.type

  const overview = useIndexOverview()
  const queued = (overview.data?.pendingJobs ?? 0) > 0
  const items = useIndexItems(
    {
      sourceType,
      status: search.status,
      search: query,
      sort: search.sort as IndexItemSortField | undefined,
      order: search.order,
      page,
      pageSize,
    },
    queued,
  )
  useClampPage(page, items.data?.pages, items.isPlaceholderData, setPage)
  const reindexPending = useReindexPending()
  const reindexMany = useReindexMany()
  // The action waiting for the admin's confirmation
  const [confirming, setConfirming] = useState<"pending" | "selected" | null>(null)

  // Selected items by key, kept across pages. A different list (filters, search or
  // organization) starts a new selection.
  const [selection, setSelection] = useState<Map<string, IndexItem>>(new Map())
  const listKey = `${organizationId}|${sourceType}|${search.status}|${query}`
  const [selectionListKey, setSelectionListKey] = useState(listKey)
  if (listKey !== selectionListKey) {
    setSelectionListKey(listKey)
    setSelection(new Map())
  }
  const toggleItem = (item: IndexItem) =>
    setSelection((current) => {
      const next = new Map(current)
      if (!next.delete(itemKey(item))) next.set(itemKey(item), item)
      return next
    })
  const togglePage = (pageItems: IndexItem[]) =>
    setSelection((current) => {
      const next = new Map(current)
      const allSelected = pageItems.every((item) => next.has(itemKey(item)))
      for (const item of pageItems) {
        if (allSelected) next.delete(itemKey(item))
        else next.set(itemKey(item), item)
      }
      return next
    })

  const setSearch = (patch: Partial<IndexingSearch>) =>
    void navigate({
      to: ".",
      search: (previous) => ({ ...previous, page: undefined, ...patch }),
    })

  const pendingToIndex =
    overview.data?.types.reduce((sum, type) => sum + type.notIndexed + type.failed, 0) ?? 0
  const lastFinished = overview.data?.lastJobFinishedAt
  const workerSilent =
    queued && (!lastFinished || Date.now() - new Date(lastFinished).getTime() > STALE_WORKER_MS)

  const onReindexPending = () =>
    reindexPending.mutate(undefined, {
      onSettled: () => setConfirming(null),
      onSuccess: (count) =>
        toast.add({
          type: "success",
          title: count > 0 ? "Indexación en cola" : "No hay nada pendiente",
          description:
            count > 0 ? `${plural(count, "elemento", "elementos")} se indexarán en breve.` : undefined,
        }),
    })

  const onReindexSelected = () =>
    reindexMany.mutate([...selection.values()], {
      onSettled: () => setConfirming(null),
      onSuccess: ({ queued, skipped }) => {
        toast.add({
          type: "success",
          title: queued > 0 ? "Reindexación en cola" : "No se ha encolado nada",
          description: [
            queued > 0 ? `${plural(queued, "elemento", "elementos")} se reindexarán en breve.` : null,
            skipped > 0
              ? `${plural(skipped, "se omitió", "se omitieron")} (excluidos o ya en cola).`
              : null,
          ]
            .filter(Boolean)
            .join(" "),
        })
        setSelection(new Map())
      },
    })

  // Changing organization changes the content: start again from the first page
  const previousOrganization = useRef(organizationId)
  useEffect(() => {
    if (previousOrganization.current === organizationId) return
    previousOrganization.current = organizationId
    void navigate({ to: ".", search: {}, replace: true })
  }, [organizationId, navigate])

  return (
    <div className="@container/main flex flex-1 flex-col gap-6 p-4 pt-0">
      <PageHeader
        title="Indexación"
        description="Contenido de la organización que la búsqueda y el agente pueden usar. Reindexa lo que falte o excluye lo que no quieras que se consulte."
      />

      {workerSilent && (
        <Alert>
          <WarningCircleIcon />
          <AlertTitle>La cola de indexación no avanza</AlertTitle>
          <AlertDescription>
            Hay {plural(overview.data?.pendingJobs ?? 0, "trabajo", "trabajos")} en cola y
            {lastFinished
              ? ` el último terminó ${formatRelative(lastFinished)}`
              : " ninguno se ha completado todavía"}
            . Comprueba que el proceso de indexación (<code>python -m app.worker</code>) está en
            marcha.
          </AlertDescription>
        </Alert>
      )}

      {overview.isError && !isForbidden(overview.error) && (
        <Alert variant="destructive">
          <WarningCircleIcon />
          <AlertTitle>No se pudo cargar el estado del índice</AlertTitle>
          <AlertDescription className="flex flex-col items-start gap-2">
            {getErrorMessage(overview.error)}
            <Button variant="outline" size="sm" onClick={() => void overview.refetch()}>
              Reintentar
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {isForbidden(overview.error) ? (
        <Forbidden description="Solo los administradores de la organización pueden gestionar la indexación." />
      ) : (
        <>
          <div className="grid gap-4 @3xl/main:grid-cols-2">
            <IndexRadialChart types={overview.data?.types} />
            <IndexIssuesChart types={overview.data?.types} />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <ListSearchInput
              label="Buscar en el índice"
              placeholder="Buscar por título o código…"
            />
            <Select
              items={TYPE_ITEMS}
              value={sourceType ?? "all"}
              onValueChange={(value) =>
                setSearch({ type: value === "all" ? undefined : (value as IndexSourceType) })
              }
            >
              <SelectTrigger variant="pill" className="w-48" aria-label="Filtrar por tipo">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {TYPE_ITEMS.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
            <Select
              items={STATUS_ITEMS}
              value={search.status ?? "all"}
              onValueChange={(value) =>
                setSearch({ status: value === "all" ? undefined : (value as IndexItemStatus) })
              }
            >
              <SelectTrigger variant="pill" className="w-44" aria-label="Filtrar por estado">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {STATUS_ITEMS.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <Button
                    variant="default"
                    className="ml-auto"
                    disabled={reindexPending.isPending || reindexMany.isPending}
                  />
                }
              >
                {reindexPending.isPending || reindexMany.isPending ? (
                  <Spinner data-icon="inline-start" />
                ) : (
                  <StackPlusIcon data-icon="inline-start" />
                )}
                Reindexar
                <CaretDownIcon data-icon="inline-end" />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-fit">
                <DropdownMenuItem disabled={pendingToIndex === 0} onClick={() => setConfirming("pending")}>
                  Pendientes{pendingToIndex > 0 ? ` (${pendingToIndex})` : ""}
                </DropdownMenuItem>
                <DropdownMenuItem disabled={selection.size === 0} onClick={() => setConfirming("selected")}>
                  Seleccionados{selection.size > 0 ? ` (${selection.size})` : ""}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>

          {items.isPending ? (
            <div className="flex flex-col gap-3">
              {Array.from({ length: 5 }, (_, index) => (
                <div key={index} className="flex items-center justify-between gap-4">
                  <div className="flex flex-1 flex-col gap-1.5">
                    <Skeleton className="h-4 w-64" />
                    <Skeleton className="h-3 w-32" />
                  </div>
                  <Skeleton className="h-5 w-24" />
                </div>
              ))}
            </div>
          ) : items.isError ? (
            <Alert variant="destructive">
              <WarningCircleIcon />
              <AlertTitle>No se pudo cargar el listado</AlertTitle>
              <AlertDescription className="flex flex-col items-start gap-2">
                {getErrorMessage(items.error)}
                <Button variant="outline" size="sm" onClick={() => void items.refetch()}>
                  Reintentar
                </Button>
              </AlertDescription>
            </Alert>
          ) : items.data.total === 0 && (query || search.status) ? (
            <NoSearchResults nothing="Ningún elemento" />
          ) : items.data.total === 0 ? (
            <Empty>
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <DatabaseIcon />
                </EmptyMedia>
                <EmptyTitle>Nada que indexar</EmptyTitle>
                <EmptyDescription>
                  Todavía no hay {sourceType ? SOURCE_TYPE_LABELS[sourceType].toLowerCase() : "contenido"}{" "}
                  en esta organización.
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            <div className="flex flex-col gap-3">
              <IndexItemsTable
                items={items.data.items}
                selected={new Set(selection.keys())}
                onToggle={toggleItem}
                onTogglePage={togglePage}
                sorting={sorting}
              />
              <ListPagination
                label="Paginación del índice"
                page={items.data.page}
                pages={items.data.pages}
                pageSize={items.data.pageSize}
                total={items.data.total}
                count={items.data.items.length}
                onPageSizeChange={(next) => void setPageSize(next)}
              />
            </div>
          )}
        </>
      )}

      <ConfirmDialog
        open={confirming !== null}
        onOpenChange={(open) => !open && setConfirming(null)}
        variant="default"
        title={
          confirming === "selected" ? "¿Reindexar los elementos seleccionados?" : "¿Reindexar los pendientes?"
        }
        description={
          confirming === "selected"
            ? `Se pondrán en cola ${plural(selection.size, "elemento seleccionado", "elementos seleccionados")}. Los excluidos y los que ya están en cola se omitirán. Si su texto no ha cambiado, no se generan embeddings de nuevo.`
            : `Se pondrán en cola ${plural(pendingToIndex, "elemento sin indexar o con error", "elementos sin indexar o con error")}. El proceso de indexación los irá procesando y generará embeddings con Gemini, con el consumo de cuota que eso supone.`
        }
        confirmLabel="Reindexar"
        pending={reindexPending.isPending || reindexMany.isPending}
        onConfirm={confirming === "selected" ? onReindexSelected : onReindexPending}
      />
    </div>
  )
}
