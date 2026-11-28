import { useParams } from "@tanstack/react-router"
import { useQuery } from "@tanstack/react-query"

import { currentOrganizationQueryOptions } from "@/hooks/queries/organizations/organizations.query"

/** Breadcrumb of the organization detail: the organization's name (shares the page's query). */
export function OrganizationDetailBreadcrumb(): string {
  const { organizationId } = useParams({
    from: "/_authenticated/admin/organizations/$organizationId",
  })
  const organization = useQuery(currentOrganizationQueryOptions(organizationId))
  return organization.data?.name ?? "Organización"
}
