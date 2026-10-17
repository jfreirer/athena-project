import { createFileRoute, stripSearchParams } from '@tanstack/react-router'

import { DEFAULT_PAGE_SIZE, validateListSearch } from '@/lib/list-search'
import { validateTaskSearch, type TaskSearch } from '@/lib/task-search'
import { ProjectBacklogPage } from '@/pages/tasks/project-backlog-page'

/** Filters and sorting of the tasks, plus the page (`?page=2&pageSize=20`). */
type BacklogSearch = TaskSearch & { page?: number; pageSize?: number }

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/')({
  validateSearch: (search: Record<string, unknown>): BacklogSearch => {
    const { page, pageSize } = validateListSearch(search)
    return { ...validateTaskSearch(search), page, pageSize }
  },
  // Default values are not written to the URL
  search: {
    middlewares: [stripSearchParams<BacklogSearch>({ page: 1, pageSize: DEFAULT_PAGE_SIZE })],
  },
  component: ProjectBacklogPage,
})
