import { createFileRoute } from '@tanstack/react-router'

import { SemanticSearchPage } from '@/pages/search/semantic-search-page'

export const Route = createFileRoute('/_authenticated/search/')({
  staticData: { breadcrumb: 'Busqueda' },
  component: SemanticSearchPage,
})
