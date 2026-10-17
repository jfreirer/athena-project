import { createFileRoute } from '@tanstack/react-router'

import { ProjectOverviewLayout } from '@/pages/projects/project-overview-layout'

/** Pathless layout: project header and the tabs (backlog, board, members). */
export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview')({
  component: ProjectOverviewLayout,
})
