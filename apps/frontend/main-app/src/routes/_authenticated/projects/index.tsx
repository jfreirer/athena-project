import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, validateListSearch } from '@/lib/list-search'
import { ProjectsPage } from '@/pages/projects/projects-page'

// Every member of the active organization can open the list: organization admins see
// every project, everybody else only theirs. The page handles a 403 itself.
export const Route = createFileRoute('/_authenticated/projects/')({
  validateSearch: validateListSearch,
  search: { middlewares: listSearchMiddlewares },
  component: ProjectsPage,
})
