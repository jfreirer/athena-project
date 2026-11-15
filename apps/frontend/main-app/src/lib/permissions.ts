import type { OrganizationRole } from '@/services/organizations/organizations.types'
import type { ProjectRole } from '@/services/projects/projects.types'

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
  'projects:read': 'member',
  /** Create and delete projects, and manage every project without a project role. */
  'projects:manage': 'admin',
  /** See and control what the organization has indexed (search and assistant). */
  'indexing:manage': 'admin',
} as const satisfies Record<string, OrganizationRole>

/** Platform actions: not tied to an organization, superadmin only. */
const PLATFORM_PERMISSIONS = [
  'organizations:list-all',
  'organizations:create',
  'organizations:delete',
  /** General settings of the application (Google API key, automatic indexing). */
  'settings:manage',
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

/**
 * Roles inside one project (`ProjectRole` in `app/modules/projects/models.py`).
 * Organization admins (and superadmins) have every project role in every project:
 * see `ProjectContext.has_role` in `app/modules/projects/dependencies.py`.
 */
const PROJECT_ROLE_LEVELS: Record<ProjectRole, number> = {
  viewer: 10,
  member: 20,
  admin: 30,
}

/** Actions inside one project and the minimum project role they require. */
const PROJECT_PERMISSIONS = {
  'project:read': 'viewer',
  /** Edit the project (name, description) and manage its members. */
  'project:manage': 'admin',
  /** Create and edit epics, tasks and subtasks. */
  'tasks:write': 'member',
  'tasks:delete': 'admin',
  /** Change the statuses and transitions of the project's workflow. */
  'workflow:manage': 'admin',
} as const satisfies Record<string, ProjectRole>

export type ProjectPermission = keyof typeof PROJECT_PERMISSIONS

export function canInProject(
  subject: PermissionSubject,
  projectRole: ProjectRole | null,
  permission: ProjectPermission,
): boolean {
  if (can(subject, 'projects:manage')) return true
  const minimum = PROJECT_PERMISSIONS[permission]
  return projectRole !== null && PROJECT_ROLE_LEVELS[projectRole] >= PROJECT_ROLE_LEVELS[minimum]
}
