import { createFileRoute } from '@tanstack/react-router'

import { ProjectWorkflowPage } from '@/pages/projects/project-workflow-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/workflow')({
  staticData: { breadcrumb: 'Flujo de trabajo' },
  component: ProjectWorkflowPage,
})
