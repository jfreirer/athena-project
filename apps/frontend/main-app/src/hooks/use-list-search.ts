import { useCallback, useEffect } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'

import { DEFAULT_PAGE_SIZE, type ListSearch } from '@/lib/list-search'

/**
 * Page and page size of the current list route (see `validateListSearch`), and
 * setters that update the URL keeping the rest of its search params.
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

  return { page, pageSize, setPage, setPageSize }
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
