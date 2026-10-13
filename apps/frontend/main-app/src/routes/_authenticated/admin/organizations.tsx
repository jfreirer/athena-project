import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { listSearchMiddlewares, validateListSearch } from '@/lib/list-search'
import { OrganizationsPage } from '@/pages/admin/organizations-page'

/** Platform administration of every organization: superadmin only. */
export const Route = createFileRoute('/_authenticated/admin/organizations')({
  beforeLoad: ({ context }) => ensurePermission(context, 'organizations:list-all'),
  validateSearch: validateListSearch,
  search: { middlewares: listSearchMiddlewares },
  staticData: { breadcrumb: 'Organizaciones' },
  component: OrganizationsPage,
})
