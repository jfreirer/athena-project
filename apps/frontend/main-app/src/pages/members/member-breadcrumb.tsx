import { useParams } from "@tanstack/react-router"

import { useMember } from "@/hooks/queries/members/use-member"

/** Breadcrumb of the member detail: the member's name (shares the page's query). */
export function MemberBreadcrumb() {
  const { userId } = useParams({ from: "/_authenticated/members/$userId" })
  const member = useMember(userId)
  return member.data ? member.data.fullName?.trim() || member.data.email : "Usuario"
}
