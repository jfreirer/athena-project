import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, sortableListSearch } from '@/lib/list-search'
import { TeamsPage } from '@/pages/teams/teams-page'
import { TEAM_SORT_FIELDS } from '@/services/teams/teams.service'

// Every member of the active organization can see the teams. The page handles a 403 itself.
export const Route = createFileRoute('/_authenticated/teams/')({
  validateSearch: sortableListSearch(TEAM_SORT_FIELDS),
  search: { middlewares: listSearchMiddlewares },
  component: TeamsPage,
})
