import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { OrganizationDetailBreadcrumb } from '@/pages/admin/organization-detail-breadcrumb'
import { OrganizationDetailPage } from '@/pages/admin/organization-detail-page'

/** One organization of the platform: superadmin only. */
export const Route = createFileRoute('/_authenticated/admin/organizations/$organizationId')({
  beforeLoad: ({ context }) => ensurePermission(context, 'organizations:list-all'),
  staticData: { breadcrumb: OrganizationDetailBreadcrumb },
  component: OrganizationDetailRoute,
})

function OrganizationDetailRoute() {
  const { organizationId } = Route.useParams()
  return <OrganizationDetailPage organizationId={organizationId} />
}
