import { createFileRoute } from '@tanstack/react-router'

import { listSearchMiddlewares, validateListSearch } from '@/lib/list-search'
import { MembersPage } from '@/pages/members/members-page'

// Every member of the active organization can see this page; managing members
// (admin/superadmin) is gated inside it. The page handles a 403 from the API itself.
export const Route = createFileRoute('/_authenticated/members/')({
  validateSearch: validateListSearch,
  search: { middlewares: listSearchMiddlewares },
  component: MembersPage,
})
