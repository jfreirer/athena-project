import type { ReactNode } from "react"

import { usePermissions } from "@/hooks/use-permissions"
import type { Permission } from "@/lib/permissions"

interface CanProps {
  permission: Permission
  children: ReactNode
  /** Rendered when the permission is missing (default: nothing). */
  fallback?: ReactNode
}

/**
 * Renders `children` only if the current user has `permission` in the active organization.
 * UI only: the API enforces the same rules.
 */
export function Can({ permission, children, fallback = null }: CanProps) {
  const { can } = usePermissions()
  return can(permission) ? children : fallback
}
