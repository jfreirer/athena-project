import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { AnalysisPage } from '@/pages/analysis/analysis-page'
import { validateAnalysisSearch } from '@/pages/analysis/analysis-state'

export const Route = createFileRoute('/_authenticated/analysis/')({
  staticData: { breadcrumb: 'Análisis' },
  validateSearch: validateAnalysisSearch,
  beforeLoad: ({ context }) => ensurePermission(context, 'projects:read'),
  component: AnalysisPage,
})
