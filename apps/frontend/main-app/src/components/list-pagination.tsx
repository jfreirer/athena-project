import { useId } from "react"
import { createLink } from "@tanstack/react-router"

import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination"
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { PAGE_SIZES, type ListSearch } from "@/lib/list-search"
import { cn } from "@/lib/utils"

// Router-aware versions: navigate client-side and keep the rest of the search params
const PageLink = createLink(PaginationLink)
const PreviousLink = createLink(PaginationPrevious)
const NextLink = createLink(PaginationNext)

const PAGE_SIZE_ITEMS = PAGE_SIZES.map((size) => ({ value: size, label: String(size) }))

/** Page numbers to show: first, last and the neighbours of the current one ("…" = gap). */
function pageWindow(page: number, pages: number): (number | "gap")[] {
  const shown = new Set([1, pages, page - 1, page, page + 1])
  const numbers = [...shown].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b)

  return numbers.flatMap((n, index) => {
    const previous = numbers[index - 1]
    if (previous === undefined || n === previous + 1) return [n]
    // A gap of a single page is shown as that page, not as "…"
    return n === previous + 2 ? [previous + 1, n] : ["gap" as const, n]
  })
}

interface ListPaginationProps {
  /** Accessible name of the navigation, e.g. "Paginación de usuarios". */
  label: string
  page: number
  pages: number
  pageSize: number
  total: number
  /** Items on the current page. */
  count: number
  onPageSizeChange: (pageSize: number) => void
  /**
   * Controlled mode: the page lives in the state of the caller and the links become buttons.
   * Without it, the page is a `?page=` of the URL.
   */
  onPageChange?: (page: number) => void
}

/** Range, page size selector and page links of a paginated list (state lives in the URL). */
export function ListPagination({
  label,
  page,
  pages,
  pageSize,
  total,
  count,
  onPageSizeChange,
  onPageChange,
}: ListPaginationProps) {
  const first = total === 0 ? 0 : (page - 1) * pageSize + 1
  const last = (page - 1) * pageSize + count
  const isFirst = page <= 1
  const isLast = page >= pages
  const disabledLink = "pointer-events-none opacity-50"
  const pageSizeId = useId()

  return (
    <div className="flex flex-col-reverse items-center justify-between gap-3 sm:flex-row">
      <div className="flex items-center gap-4 text-sm text-muted-foreground">
        <span className="tabular-nums">
          {first}–{last} de {total}
        </span>
        <div className="flex items-center gap-2">
          <label htmlFor={pageSizeId} className="whitespace-nowrap">
            Por página
          </label>
          <Select
            items={PAGE_SIZE_ITEMS}
            value={pageSize}
            onValueChange={(value) => value && onPageSizeChange(value)}
          >
            <SelectTrigger id={pageSizeId} size="sm" variant="pill">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectGroup>
                {PAGE_SIZE_ITEMS.map((item) => (
                  <SelectItem key={item.value} value={item.value}>
                    {item.label}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>
        </div>
      </div>

      {pages > 1 && (
        <Pagination aria-label={label} className="mx-0 w-auto">
          <PaginationContent>
            <PaginationItem>
              {onPageChange ? (
                <PaginationPrevious
                  role="button"
                  tabIndex={isFirst ? -1 : 0}
                  text="Anterior"
                  aria-label="Página anterior"
                  aria-disabled={isFirst}
                  className={cn("cursor-pointer", isFirst && disabledLink)}
                  onClick={() => !isFirst && onPageChange(page - 1)}
                  onKeyDown={(event) => event.key === "Enter" && !isFirst && onPageChange(page - 1)}
                />
              ) : (
                <PreviousLink
                  to="."
                  search={(previous: ListSearch) => ({ ...previous, page: page - 1 })}
                  text="Anterior"
                  aria-label="Página anterior"
                  aria-disabled={isFirst}
                  tabIndex={isFirst ? -1 : undefined}
                  className={cn(isFirst && disabledLink)}
                />
              )}
            </PaginationItem>
            {pageWindow(page, pages).map((item, index) =>
              item === "gap" ? (
                <PaginationItem key={`gap-${index}`}>
                  <PaginationEllipsis />
                </PaginationItem>
              ) : (
                <PaginationItem key={item}>
                  {onPageChange ? (
                    <PaginationLink
                      role="button"
                      tabIndex={0}
                      isActive={item === page}
                      aria-label={`Página ${item}`}
                      className="cursor-pointer"
                      onClick={() => onPageChange(item)}
                      onKeyDown={(event) => event.key === "Enter" && onPageChange(item)}
                    >
                      {item}
                    </PaginationLink>
                  ) : (
                    <PageLink
                      to="."
                      search={(previous: ListSearch) => ({ ...previous, page: item })}
                      isActive={item === page}
                      aria-label={`Página ${item}`}
                    >
                      {item}
                    </PageLink>
                  )}
                </PaginationItem>
              ),
            )}
            <PaginationItem>
              {onPageChange ? (
                <PaginationNext
                  role="button"
                  tabIndex={isLast ? -1 : 0}
                  text="Siguiente"
                  aria-label="Página siguiente"
                  aria-disabled={isLast}
                  className={cn("cursor-pointer", isLast && disabledLink)}
                  onClick={() => !isLast && onPageChange(page + 1)}
                  onKeyDown={(event) => event.key === "Enter" && !isLast && onPageChange(page + 1)}
                />
              ) : (
                <NextLink
                  to="."
                  search={(previous: ListSearch) => ({ ...previous, page: page + 1 })}
                  text="Siguiente"
                  aria-label="Página siguiente"
                  aria-disabled={isLast}
                  tabIndex={isLast ? -1 : undefined}
                  className={cn(isLast && disabledLink)}
                />
              )}
            </PaginationItem>
          </PaginationContent>
        </Pagination>
      )}
    </div>
  )
}
