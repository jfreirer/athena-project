import { createFileRoute } from '@tanstack/react-router'

import { ProjectMembersPage } from '@/pages/projects/project-members-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/members')({
  staticData: { breadcrumb: 'Miembros' },
  component: ProjectMembersPage,
})
