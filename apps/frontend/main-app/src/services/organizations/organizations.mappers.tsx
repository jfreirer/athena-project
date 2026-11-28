import { BuildingsIcon } from "@phosphor-icons/react"

import type {
  Organization,
  OrganizationBaseDto,
  OrganizationDto,
  OrganizationRole,
} from "./organizations.types"

/**
 * Names of the organization roles. The stored (and API) value of the second one stays
 * `member`; it is shown as "Project Manager".
 */
export const ORGANIZATION_ROLE_LABELS: Record<OrganizationRole, string> = {
  admin: "Administrador",
  member: "Project Manager",
  contributor: "Miembro",
}

/** The role inside a sentence ("ya es administrador", "ya es Project Manager"). */
export const ORGANIZATION_ROLE_NOUNS: Record<OrganizationRole, string> = {
  admin: "administrador",
  member: "Project Manager",
  contributor: "miembro",
}

export const ORGANIZATION_ROLE_DESCRIPTIONS: Record<OrganizationRole, string> = {
  admin: "Control total de la organización: ajustes, usuarios, equipos y todos los proyectos.",
  member:
    "Crea proyectos y gestiona los suyos. Ve todos los proyectos de la organización y busca sobre ellos, y consulta sus usuarios y equipos, pero no los modifica.",
  contributor:
    "Ve su espacio de trabajo: los proyectos en los que participa, donde crea y edita tareas. Lee la documentación de la organización y usa la búsqueda y el asistente sobre ella y sobre sus proyectos. No crea proyectos, ni gestiona personas o flujos de trabajo, ni ve usuarios ni equipos.",
}

/** Label of the platform role (`User.isSuperadmin`). */
export const SUPERADMIN_LABEL = "Superadmin"

export function toOrganization(dto: OrganizationDto | OrganizationBaseDto): Organization {
  return {
    id: dto.organization_id,
    name: dto.name,
    description: dto.description,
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
    description: organization.description,
    roleLabel: organization.role ? ORGANIZATION_ROLE_LABELS[organization.role] : SUPERADMIN_LABEL,
  }
}

export type OrganizationSwitcherItem = ReturnType<typeof toOrganizationSwitcherItem>
