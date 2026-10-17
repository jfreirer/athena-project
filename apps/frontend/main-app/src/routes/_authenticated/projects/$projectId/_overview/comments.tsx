import { createFileRoute } from '@tanstack/react-router'

import { ProjectCommentsPage } from '@/pages/projects/project-comments-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/comments')({
  staticData: { breadcrumb: 'Comentarios' },
  component: ProjectCommentsPage,
})
