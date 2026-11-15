import { Badge } from "@/components/ui/badge"
import {
  ORGANIZATION_ROLE_LABELS,
  SUPERADMIN_LABEL,
} from "@/services/organizations/organizations.mappers"
import type { OrganizationRole } from "@/services/organizations/organizations.types"

/** Organization role (`role`) or platform role (`superadmin`) as a badge. */
export function RoleBadge({ role }: { role: OrganizationRole | "superadmin" }) {
  if (role === "superadmin") return <Badge variant="secondary">{SUPERADMIN_LABEL}</Badge>
  return (
    <Badge variant={role === "admin" ? "default" : "secondary"}>
      {ORGANIZATION_ROLE_LABELS[role]}
    </Badge>
  )
}
