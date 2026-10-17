import { stripSearchParams } from '@tanstack/react-router'

import type { SortOrder } from '@/lib/http/pagination'

/** Search params of a list page (`?page=2&pageSize=20&q=ana&sort=email&order=desc`). */
export interface ListSearch {
  page?: number
  pageSize?: number
  /** Search text. */
  q?: string
  /** Field the list is sorted by (the API's default when omitted). */
  sort?: string
  order?: SortOrder
}

export const PAGE_SIZES = [10, 20, 50] as const
export const DEFAULT_PAGE_SIZE = 10

function positiveInt(value: unknown) {
  const number = Number(value)
  return Number.isInteger(number) && number >= 1 ? number : undefined
}

/**
 * For a route's `validateSearch`. Invalid values fall back to the defaults instead of
 * failing. `sortFields`: fields the list can be sorted by (others are dropped).
 */
export function validateListSearch(
  search: Record<string, unknown>,
  sortFields: readonly string[] = [],
): ListSearch {
  const pageSize = positiveInt(search.pageSize)
  const q = typeof search.q === 'string' ? search.q.slice(0, 255) : ''
  const sort = typeof search.sort === 'string' && sortFields.includes(search.sort) ? search.sort : undefined
  return {
    page: positiveInt(search.page),
    pageSize: PAGE_SIZES.includes(pageSize as never) ? pageSize : undefined,
    q: q.trim() ? q : undefined,
    sort,
    order: sort && (search.order === 'asc' || search.order === 'desc') ? search.order : undefined,
  }
}

/** `validateSearch` of a list page that can be sorted by `sortFields`. */
export const sortableListSearch =
  (sortFields: readonly string[]) => (search: Record<string, unknown>) =>
    validateListSearch(search, sortFields)

/** For a route's `search.middlewares`: default values are not written to the URL. */
export const listSearchMiddlewares = [
  stripSearchParams<ListSearch>({ page: 1, pageSize: DEFAULT_PAGE_SIZE }),
]
