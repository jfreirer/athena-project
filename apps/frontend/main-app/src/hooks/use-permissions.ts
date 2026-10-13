import { useCallback } from 'react'

import { useCurrentUser } from '@/hooks/queries/auth/use-current-user'
import { useCurrentOrganization } from '@/hooks/queries/organizations/use-current-organization'
import { can as canDo, type Permission } from '@/lib/permissions'

/**
 * Permissions of the current user in the active organization. Only under `_authenticated`.
 *
 * Organization permissions are `false` while the active organization is loading;
 * platform permissions (superadmin) are known right away.
 */
export function usePermissions() {
  const { data: user } = useCurrentUser()
  const { data: organization, isPending } = useCurrentOrganization()

  const isSuperadmin = user.isSuperadmin
  const role = organization?.role ?? null

  const can = useCallback(
    (permission: Permission) => canDo({ isSuperadmin, role }, permission),
    [isSuperadmin, role],
  )

  return {
    can,
    isSuperadmin,
    /** Role in the active organization (null: not a member, e.g. a superadmin). */
    role,
    /** True while the role in the active organization is unknown. */
    isPending: isPending && !isSuperadmin,
  }
}
