import { createFileRoute } from '@tanstack/react-router'

import { MemberBreadcrumb } from '@/pages/members/member-breadcrumb'
import { MemberDetailPage } from '@/pages/members/member-detail-page'

// Every member of the active organization can see another member's detail;
// managing it (role, removal) is gated inside.
export const Route = createFileRoute('/_authenticated/members/$userId')({
  staticData: { breadcrumb: MemberBreadcrumb },
  component: MemberDetailRoute,
})

function MemberDetailRoute() {
  const { userId } = Route.useParams()
  return <MemberDetailPage userId={userId} />
}
