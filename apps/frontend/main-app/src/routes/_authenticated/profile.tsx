import { createFileRoute } from '@tanstack/react-router'

import { ProfilePage } from '@/pages/profile/profile-page'

/** The logged-in user's own account. Any authenticated user. */
export const Route = createFileRoute('/_authenticated/profile')({
  staticData: { breadcrumb: 'Mi perfil' },
  component: ProfilePage,
})
