import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { SemanticSearchPage } from '@/pages/search/semantic-search-page'

export const Route = createFileRoute('/_authenticated/search/')({
  staticData: { breadcrumb: 'Busqueda' },
  beforeLoad: ({ context }) => ensurePermission(context, 'organization:read'),
  component: SemanticSearchPage,
})
