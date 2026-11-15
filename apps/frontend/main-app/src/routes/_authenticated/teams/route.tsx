import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'

/** Groups the team list and the team detail under the "Equipos" breadcrumb. */
export const Route = createFileRoute('/_authenticated/teams')({
  staticData: { breadcrumb: 'Equipos' },
  beforeLoad: ({ context }) => ensurePermission(context, 'teams:read'),
})
