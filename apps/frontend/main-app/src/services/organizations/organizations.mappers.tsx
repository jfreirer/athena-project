import { Building2Icon } from "lucide-react"

import type { Organization, OrganizationDto, OrganizationRole } from "./organizations.types"

export const ORGANIZATION_ROLE_LABELS: Record<OrganizationRole, string> = {
  owner: "Propietario",
  admin: "Administrador",
  member: "Miembro",
  guest: "Invitado",
}

export function toOrganization(dto: OrganizationDto): Organization {
  return {
    id: dto.organization_id,
    name: dto.name,
    domain: dto.domain,
    role: dto.role,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

export function toOrganizationSwitcherItem(organization: Organization) {
  return {
    id: organization.id,
    name: organization.name,
    logo: <Building2Icon />,
    description: organization.domain ?? ORGANIZATION_ROLE_LABELS[organization.role],
  }
}

export type OrganizationSwitcherItem = ReturnType<typeof toOrganizationSwitcherItem>
