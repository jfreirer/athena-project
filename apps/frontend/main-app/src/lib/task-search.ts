import type { SortOrder } from '@/lib/http/pagination'
import { TASK_SORT_FIELDS } from '@/services/tasks/tasks.mappers'
import type { TaskFilters } from '@/services/tasks/tasks.types'

/** Status filter of the backlog: `open` (any status not done) or a status id. */
export type TaskStatusFilter = 'open' | (string & {})

/**
 * Filters of the backlog and the board, kept in the URL so they survive reloads
 * and can be shared (`?q=login&assignee=me`).
 */
export interface TaskSearch {
  /** Text in the title, or a task number (12, #12, ATH-12). */
  q?: string
  /** `me`, `none` (unassigned) or a user id. */
  assignee?: string
  status?: TaskStatusFilter
  /** Only the tasks of this epic (its number). Board only. */
  epic?: number
  /** Column the backlog is sorted by (a `TaskSortField`; default: number). Backlog only. */
  sort?: string
  order?: SortOrder
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** For a route's `validateSearch`. Invalid values are dropped instead of failing. */
export function validateTaskSearch(search: Record<string, unknown>): TaskSearch {
  const q = typeof search.q === 'string' ? search.q.slice(0, 255) : ''
  const assignee = typeof search.assignee === 'string' ? search.assignee : ''
  const status = typeof search.status === 'string' ? search.status : ''
  const epic = Number(search.epic)
  const sort = TASK_SORT_FIELDS.find((field) => field === search.sort)
  return {
    q: q.trim() ? q : undefined,
    assignee: assignee === 'me' || assignee === 'none' || UUID.test(assignee) ? assignee : undefined,
    status: status === 'open' || UUID.test(status) ? status : undefined,
    epic: Number.isInteger(epic) && epic >= 1 ? epic : undefined,
    sort,
    order: sort && (search.order === 'asc' || search.order === 'desc') ? search.order : undefined,
  }
}

export const hasTaskFilters = (search: TaskSearch) =>
  !!(search.q || search.assignee || search.status || search.epic)

/** API filters of the URL search (`me` is resolved with the current user's id). */
export function toTaskFilters(search: TaskSearch, currentUserId: string): TaskFilters {
  return {
    search: search.q?.trim() || undefined,
    assigneeId:
      search.assignee && search.assignee !== 'none'
        ? search.assignee === 'me'
          ? currentUserId
          : search.assignee
        : undefined,
    unassigned: search.assignee === 'none' || undefined,
    statusCategories: search.status === 'open' ? ['todo', 'in_progress'] : undefined,
    statusIds: search.status && search.status !== 'open' ? [search.status] : undefined,
    parentNumber: search.epic,
  }
}
