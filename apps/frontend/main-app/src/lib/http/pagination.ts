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
