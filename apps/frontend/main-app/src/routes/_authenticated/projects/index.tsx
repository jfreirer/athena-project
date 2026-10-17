import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, sortableListSearch } from '@/lib/list-search'
import { ProjectsPage } from '@/pages/projects/projects-page'
import { PROJECT_SORT_FIELDS } from '@/services/projects/projects.service'

// Every member of the active organization can open the list: organization admins see
// every project, everybody else only theirs. The page handles a 403 itself.
export const Route = createFileRoute('/_authenticated/projects/')({
  validateSearch: sortableListSearch(PROJECT_SORT_FIELDS),
  search: { middlewares: listSearchMiddlewares },
  component: ProjectsPage,
})
