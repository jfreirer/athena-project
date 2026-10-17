/**
 * Role of the user inside one organization (`MembershipRole` in the domain API).
 * Platform-wide control is not an organization role: see `User.isSuperadmin`.
 */
export type OrganizationRole = 'admin' | 'member'

/** `MyOrganizationRead` in the domain API. */
export interface OrganizationDto {
  organization_id: string
  name: string
  domain: string | null
  created_at: string | null
  updated_at: string | null
  /** null when a superadmin sees an organization it does not belong to. */
  role: OrganizationRole | null
}

/** `OrganizationRead` in the domain API (create response). */
export type OrganizationBaseDto = Omit<OrganizationDto, 'role'>

export interface Organization {
  id: string
  name: string
  domain: string | null
  /** Role of the current user in this organization (null: superadmin without membership). */
  role: OrganizationRole | null
  createdAt: string | null
  updatedAt: string | null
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
  domain: string | null
}
