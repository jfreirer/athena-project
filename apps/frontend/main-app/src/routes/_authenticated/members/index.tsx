import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, sortableListSearch } from '@/lib/list-search'
import { MembersPage } from '@/pages/members/members-page'
import { MEMBER_SORT_FIELDS } from '@/services/members/members.service'

// Every member of the active organization can see this page; managing members
// (admin/superadmin) is gated inside it. The page handles a 403 from the API itself.
export const Route = createFileRoute('/_authenticated/members/')({
  validateSearch: sortableListSearch(MEMBER_SORT_FIELDS),
  search: { middlewares: listSearchMiddlewares },
  component: MembersPage,
})
