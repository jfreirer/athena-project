import { createFileRoute } from '@tanstack/react-router'

/** Groups the member list and the member detail under the "Usuarios" breadcrumb. */
export const Route = createFileRoute('/_authenticated/members')({
  staticData: { breadcrumb: 'Usuarios' },
})
