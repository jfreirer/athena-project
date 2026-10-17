import { createFileRoute } from '@tanstack/react-router'

import { MemberBreadcrumb } from '@/pages/members/member-breadcrumb'
import { MemberDetailPage } from '@/pages/members/member-detail-page'
import { MEMBER_TABS } from '@/pages/members/member-tabs'
import { tabSearch } from '@/hooks/use-url-tab'

// Every member of the active organization can see another member's detail;
// managing it (role, removal) is gated inside.
export const Route = createFileRoute('/_authenticated/members/$userId')({
  staticData: { breadcrumb: MemberBreadcrumb },
  validateSearch: tabSearch(MEMBER_TABS),
  component: MemberDetailRoute,
})

function MemberDetailRoute() {
  const { userId } = Route.useParams()
  return <MemberDetailPage userId={userId} />
}
