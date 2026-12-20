/**
 * Role of the user inside one organization (`MembershipRole` in the domain API).
 * Platform-wide control is not an organization role: see `User.isSuperadmin`.
 */
/** `member` is shown as "Project Manager" and `contributor` as "Miembro" (the lowest one). */
export type OrganizationRole = 'admin' | 'member' | 'contributor'

/** `MyOrganizationRead` in the domain API. */
export interface OrganizationDto {
  organization_id: string
  name: string
  description: string | null
  created_at: string
  updated_at: string
  /** null when a superadmin sees an organization it does not belong to. */
  role: OrganizationRole | null
}

/** `OrganizationRead` in the domain API (create response). */
export type OrganizationBaseDto = Omit<OrganizationDto, 'role'>

export interface Organization {
  id: string
  name: string
  description: string | null
  /** Role of the current user in this organization (null: superadmin without membership). */
  role: OrganizationRole | null
  createdAt: string
  updatedAt: string
}

/** `OrganizationAdminRead` in the domain API (`GET /organizations/all`, superadmin). */
export interface OrganizationAdminDto extends OrganizationDto {
  member_count: number
}

export interface OrganizationAdmin extends Organization {
  memberCount: number
}

/** Body of `POST /organizations` and `PATCH /organizations/current`. */
export interface OrganizationInput {
  name: string
  /** Empty or null clears it. */
  description: string | null
}
