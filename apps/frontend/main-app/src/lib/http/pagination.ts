/** `Page[T]` in the domain API (`app/core/pagination.py`). */
export interface PageDto<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
  /** Number of pages (at least 1, even when there are no items). */
  pages: number
}

export interface PageRequest {
  page: number
  pageSize: number
}

export function toPage<TDto, T>(dto: PageDto<TDto>, mapItem: (item: TDto) => T): Page<T> {
  return {
    items: dto.items.map(mapItem),
    total: dto.total,
    page: dto.page,
    pageSize: dto.page_size,
    pages: dto.pages,
  }
}

/** Query string of a paginated request. */
export const toPageParams = ({ page, pageSize }: PageRequest) => ({ page, page_size: pageSize })

export type SortOrder = 'asc' | 'desc'

/** A page of a listing with search and sorting (`app/core/listing.py` in the API). */
export interface ListRequest<S extends string = string> extends PageRequest {
  /** Case-insensitive text contained in the listed fields. */
  search?: string
  /** Field to sort by; the API's default when omitted. */
  sort?: S
  order?: SortOrder
}

/** Query string of a listing request. */
export const toListParams = ({ search, sort, order, ...page }: ListRequest) => ({
  ...toPageParams(page),
  search: search?.trim() || undefined,
  sort,
  order,
})
