export type OrganizationRole = 'owner' | 'admin' | 'member' | 'guest'

/** `MyOrganizationRead` in the domain API. */
export interface OrganizationDto {
  organization_id: string
  name: string
  domain: string | null
  created_at: string | null
  updated_at: string | null
  role: OrganizationRole
}

export interface Organization {
  id: string
  name: string
  domain: string | null
  /** Role of the current user in this organization. */
  role: OrganizationRole
  createdAt: string | null
  updatedAt: string | null
}
