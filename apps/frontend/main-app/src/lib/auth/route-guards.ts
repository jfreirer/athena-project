import type { QueryClient } from '@tanstack/react-query'
import { redirect } from '@tanstack/react-router'

import { currentOrganizationQueryOptions } from '@/hooks/queries/organizations/organizations.query'
import { getActiveOrganizationId } from '@/lib/organizations/active-organization'
import { can, isPlatformPermission, type Permission } from '@/lib/permissions'
import type { OrganizationRole } from '@/services/organizations/organizations.types'
import type { User } from '@/services/auth/auth.types'

interface GuardContext {
  queryClient: QueryClient
  /** Provided by the `_authenticated` layout. */
  user: User
}

/**
 * For a route's `beforeLoad`: redirects to `/forbidden` unless the current user has
 * `permission` (in the active organization, for organization permissions).
 * UI only: the API enforces the same rules.
 */
export async function ensurePermission({ queryClient, user }: GuardContext, permission: Permission) {
  let role: OrganizationRole | null = null

  const organizationId = getActiveOrganizationId()
  if (!user.isSuperadmin && !isPlatformPermission(permission) && organizationId) {
    try {
      role = (await queryClient.ensureQueryData(currentOrganizationQueryOptions(organizationId))).role
    } catch {
      // Not a member of the stored organization (or it no longer exists): no role
    }
  }

  if (!can({ isSuperadmin: user.isSuperadmin, role }, permission)) {
    throw redirect({ to: '/forbidden', replace: true })
  }
}
