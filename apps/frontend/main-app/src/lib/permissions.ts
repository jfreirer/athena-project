import type { OrganizationRole } from '@/services/organizations/organizations.types'

/**
 * Client-side mirror of the domain API authorization rules.
 *
 * It only decides what the UI shows: the API enforces every rule on its own and
 * answers 403 when they are not met. Keep both in sync (`require_role`/`AdminTenant`/
 * `SuperAdmin` in `app/modules/memberships/dependencies.py`).
 *
 * - superadmin (`User.isSuperadmin`): everything, in every organization.
 * - admin: everything inside its organizations.
 * - member: read-only inside its organizations.
 */

/** Role hierarchy: higher value = more privileges (`_ROLE_LEVELS` in the API). */
const ROLE_LEVELS: Record<OrganizationRole, number> = {
  member: 10,
  admin: 20,
}

/** Actions inside the active organization and the minimum role they require. */
const ORGANIZATION_PERMISSIONS = {
  'organization:read': 'member',
  'organization:update': 'admin',
  'members:read': 'member',
  'members:manage': 'admin',
  'teams:read': 'member',
  'teams:manage': 'admin',
} as const satisfies Record<string, OrganizationRole>

/** Platform actions: not tied to an organization, superadmin only. */
const PLATFORM_PERMISSIONS = [
  'organizations:list-all',
  'organizations:create',
  'organizations:delete',
] as const

export type OrganizationPermission = keyof typeof ORGANIZATION_PERMISSIONS
export type PlatformPermission = (typeof PLATFORM_PERMISSIONS)[number]
export type Permission = OrganizationPermission | PlatformPermission

export interface PermissionSubject {
  isSuperadmin: boolean
  /** Role in the active organization; null when not a member (or none is selected). */
  role: OrganizationRole | null
}

export function isPlatformPermission(permission: Permission): permission is PlatformPermission {
  return (PLATFORM_PERMISSIONS as readonly string[]).includes(permission)
}

export function hasRole(role: OrganizationRole | null, minimum: OrganizationRole) {
  return role !== null && ROLE_LEVELS[role] >= ROLE_LEVELS[minimum]
}

export function can(subject: PermissionSubject, permission: Permission): boolean {
  if (subject.isSuperadmin) return true
  if (isPlatformPermission(permission)) return false
  return hasRole(subject.role, ORGANIZATION_PERMISSIONS[permission])
}
