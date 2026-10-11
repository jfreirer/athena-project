import { createFileRoute } from '@tanstack/react-router'

import Dashboard from '@/pages/dashboard/dashboard'

export const Route = createFileRoute('/_authenticated/')({
  staticData: { breadcrumb: 'Inicio' },
  component: Dashboard,
})
