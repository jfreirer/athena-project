import { stripSearchParams } from '@tanstack/react-router'

/** Search params of a paginated list page (`?page=2&pageSize=20`). */
export interface ListSearch {
  page?: number
  pageSize?: number
}

export const PAGE_SIZES = [10, 20, 50] as const
export const DEFAULT_PAGE_SIZE = 10

function positiveInt(value: unknown) {
  const number = Number(value)
  return Number.isInteger(number) && number >= 1 ? number : undefined
}

/** For a route's `validateSearch`. Invalid values fall back to the defaults instead of failing. */
export function validateListSearch(search: Record<string, unknown>): ListSearch {
  const pageSize = positiveInt(search.pageSize)
  return {
    page: positiveInt(search.page),
    pageSize: PAGE_SIZES.includes(pageSize as never) ? pageSize : undefined,
  }
}

/** For a route's `search.middlewares`: default values are not written to the URL. */
export const listSearchMiddlewares = [
  stripSearchParams<ListSearch>({ page: 1, pageSize: DEFAULT_PAGE_SIZE }),
]
