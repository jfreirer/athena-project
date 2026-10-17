import { createFileRoute } from '@tanstack/react-router'

/** Groups the team list and the team detail under the "Equipos" breadcrumb. */
export const Route = createFileRoute('/_authenticated/teams')({
  staticData: { breadcrumb: 'Equipos' },
})
