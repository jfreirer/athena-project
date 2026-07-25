import { Building2Icon } from "lucide-react"

import type { Organization } from "./organizations.types"

export function toOrganizationSwitcherItem(organization: Organization) {
  return {
    name: organization.name,
    logo: <Building2Icon />,
    plan: organization.dom,
  }
}
