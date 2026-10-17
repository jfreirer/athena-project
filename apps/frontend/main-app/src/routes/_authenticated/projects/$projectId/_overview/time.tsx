import { createFileRoute } from '@tanstack/react-router'

import { validateTimeRangeSearch } from '@/lib/time-range'
import { ProjectTimePage } from '@/pages/projects/project-time-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/time')({
  staticData: { breadcrumb: 'Horas' },
  validateSearch: validateTimeRangeSearch,
  component: ProjectTimePage,
})
