import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, validateListSearch } from '@/lib/list-search'
import { TeamsPage } from '@/pages/teams/teams-page'

// Every member of the active organization can see the teams. The page handles a 403 itself.
export const Route = createFileRoute('/_authenticated/teams/')({
  validateSearch: validateListSearch,
  search: { middlewares: listSearchMiddlewares },
  component: TeamsPage,
})
