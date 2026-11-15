import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { SettingsPage } from '@/pages/admin/settings-page'

/** General settings of the application: platform superadmin only. */
export const Route = createFileRoute('/_authenticated/admin/settings')({
  beforeLoad: ({ context }) => ensurePermission(context, 'settings:manage'),
  staticData: { breadcrumb: 'Configuración' },
  component: SettingsPage,
})
