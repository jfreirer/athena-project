import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { listSearchMiddlewares, sortableListSearch } from '@/lib/list-search'
import { OrganizationsPage } from '@/pages/admin/organizations-page'
import { ORGANIZATION_SORT_FIELDS } from '@/services/organizations/organizations.service'

/** Platform administration of every organization: superadmin only. */
export const Route = createFileRoute('/_authenticated/admin/organizations/')({
  beforeLoad: ({ context }) => ensurePermission(context, 'organizations:list-all'),
  validateSearch: sortableListSearch(ORGANIZATION_SORT_FIELDS),
  search: { middlewares: listSearchMiddlewares },
  staticData: { breadcrumb: 'Organizaciones' },
  component: OrganizationsPage,
})
