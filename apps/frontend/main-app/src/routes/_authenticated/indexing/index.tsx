import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { listSearchMiddlewares, validateListSearch } from '@/lib/list-search'
import { IndexingPage, type IndexingSearch } from '@/pages/indexing/indexing-page'
import { ITEM_STATUSES, SOURCE_TYPES } from '@/services/indexing/indexing.labels'
import { INDEX_SORT_FIELDS } from '@/services/indexing/indexing.types'

/** What the organization has indexed, and the controls over it: admins only. */
export const Route = createFileRoute('/_authenticated/indexing/')({
  beforeLoad: ({ context }) => ensurePermission(context, 'indexing:manage'),
  validateSearch: (search: Record<string, unknown>): IndexingSearch => ({
    ...validateListSearch(search, INDEX_SORT_FIELDS),
    type: SOURCE_TYPES.find((type) => type === search.type),
    status: ITEM_STATUSES.find((status) => status === search.status),
  }),
  search: { middlewares: listSearchMiddlewares },
  staticData: { breadcrumb: 'Indexación' },
  component: IndexingPage,
})
