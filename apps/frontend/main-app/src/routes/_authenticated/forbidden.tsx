import { createFileRoute } from '@tanstack/react-router'

import { Forbidden } from '@/components/forbidden'

/** Target of `ensurePermission` when the user lacks the permission a route requires. */
export const Route = createFileRoute('/_authenticated/forbidden')({
  staticData: { breadcrumb: 'Sin acceso' },
  component: Forbidden,
})
