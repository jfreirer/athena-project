import { BuildingsIcon } from "@phosphor-icons/react"

import type {
  Organization,
  OrganizationBaseDto,
  OrganizationDto,
  OrganizationRole,
} from "./organizations.types"

export const ORGANIZATION_ROLE_LABELS: Record<OrganizationRole, string> = {
  admin: "Administrador",
  member: "Miembro",
}

export const ORGANIZATION_ROLE_DESCRIPTIONS: Record<OrganizationRole, string> = {
  admin: "Control total de la organización: ajustes, usuarios y equipos.",
  member: "Puede consultar la organización, sus usuarios y equipos, pero no modificarlos.",
}

/** Label of the platform role (`User.isSuperadmin`). */
export const SUPERADMIN_LABEL = "Superadmin"

export function toOrganization(dto: OrganizationDto | OrganizationBaseDto): Organization {
  return {
    id: dto.organization_id,
    name: dto.name,
    domain: dto.domain,
    role: "role" in dto ? dto.role : null,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

export function toOrganizationSwitcherItem(organization: Organization) {
  return {
    id: organization.id,
    name: organization.name,
    logo: <BuildingsIcon />,
    description:
      organization.domain ??
      (organization.role ? ORGANIZATION_ROLE_LABELS[organization.role] : SUPERADMIN_LABEL),
  }
}

export type OrganizationSwitcherItem = ReturnType<typeof toOrganizationSwitcherItem>
