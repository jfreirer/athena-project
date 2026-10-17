import { createFileRoute } from '@tanstack/react-router'

import { tabSearch } from '@/hooks/use-url-tab'
import { ProfilePage } from '@/pages/profile/profile-page'
import { PROFILE_TABS } from '@/pages/profile/profile-tabs'

/** The logged-in user's own account. Any authenticated user. */
export const Route = createFileRoute('/_authenticated/profile')({
  staticData: { breadcrumb: 'Mi perfil' },
  validateSearch: tabSearch(PROFILE_TABS),
  component: ProfilePage,
})
