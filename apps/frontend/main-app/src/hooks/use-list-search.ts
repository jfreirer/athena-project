import { useCallback, useEffect } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'

import type { SortOrder } from '@/lib/http/pagination'
import { DEFAULT_PAGE_SIZE, type ListSearch } from '@/lib/list-search'

/**
 * Page, page size, search text and sorting of the current list route (see
 * `validateListSearch`), and setters that update the URL keeping the rest of its
 * search params. Changing the search or the sorting goes back to the first page
 * (`page` is dropped, so pages without pagination keep a clean URL).
 */
export function useListSearch() {
  const search: ListSearch = useSearch({ strict: false })
  const navigate = useNavigate()

  const page = search.page ?? 1
  const pageSize = search.pageSize ?? DEFAULT_PAGE_SIZE

  const setPage = useCallback(
    (nextPage: number, options?: { replace?: boolean }) =>
      navigate({
        to: '.',
        search: (previous: ListSearch) => ({ ...previous, page: nextPage }),
        replace: options?.replace,
      }),
    [navigate],
  )

  const setPageSize = useCallback(
    (nextPageSize: number) =>
      navigate({
        to: '.',
        search: (previous: ListSearch) => ({ ...previous, page: 1, pageSize: nextPageSize }),
      }),
    [navigate],
  )

  /** Typing replaces the history entry instead of adding one per keystroke. */
  const setQuery = useCallback(
    (q: string) =>
      navigate({
        to: '.',
        search: (previous: ListSearch) => ({
          ...previous,
          page: undefined,
          q: q.trim() ? q : undefined,
        }),
        replace: true,
      }),
    [navigate],
  )

  /** `field: undefined` goes back to the list's default order. */
  const setSort = useCallback(
    (field: string | undefined, order: SortOrder = 'asc') =>
      navigate({
        to: '.',
        search: (previous: ListSearch) => ({
          ...previous,
          page: undefined,
          sort: field,
          order: field ? order : undefined,
        }),
      }),
    [navigate],
  )

  return {
    page,
    pageSize,
    query: search.q ?? '',
    sort: search.sort,
    order: search.order ?? 'asc',
    setPage,
    setPageSize,
    setQuery,
    setSort,
  }
}

/**
 * Past the last page (e.g. after deleting its last item, or after switching to a
 * smaller organization): go to the last existing page.
 */
export function useClampPage(
  page: number,
  lastPage: number | undefined,
  isPlaceholderData: boolean,
  setPage: (page: number, options?: { replace?: boolean }) => unknown,
) {
  useEffect(() => {
    if (!isPlaceholderData && lastPage !== undefined && page > lastPage) {
      void setPage(lastPage, { replace: true })
    }
  }, [page, lastPage, isPlaceholderData, setPage])
}

/**
 * Sorting of the current list page, as shown by its headers. `defaultField` is the
 * API's default (ascending): choosing it again in ascending order clears the URL.
 */
export function useListSorting<S extends string>(defaultField: S) {
  const { sort, order, setSort } = useListSearch()
  const field = (sort ?? defaultField) as S
  const currentOrder: SortOrder = sort ? order : 'asc'

  /** Clicking the active column flips the order; another column starts at `firstOrder`. */
  const toggle = (next: S, firstOrder: SortOrder = 'asc') => {
    const nextOrder = next === field ? (currentOrder === 'asc' ? 'desc' : 'asc') : firstOrder
    if (next === defaultField && nextOrder === 'asc') void setSort(undefined)
    else void setSort(next, nextOrder)
  }

  return { field, order: currentOrder, toggle }
}

export type ListSorting<S extends string> = ReturnType<typeof useListSorting<S>>
