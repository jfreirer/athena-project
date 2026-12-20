import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'

/** Groups the member list and the member detail under the "Usuarios" breadcrumb. */
export const Route = createFileRoute('/_authenticated/members')({
  staticData: { breadcrumb: 'Usuarios' },
  beforeLoad: ({ context }) => ensurePermission(context, 'members:read'),
})
