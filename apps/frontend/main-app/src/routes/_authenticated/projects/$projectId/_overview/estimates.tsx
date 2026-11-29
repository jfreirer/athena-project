import { createFileRoute } from '@tanstack/react-router'

import { ProjectEstimatesPage } from '@/pages/projects/project-estimates-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/estimates')({
  staticData: { breadcrumb: 'Estimaciones' },
  component: ProjectEstimatesPage,
})
