import { createFileRoute } from '@tanstack/react-router'

import { ProjectDocumentsPage } from '@/pages/projects/project-documents-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/documents')({
  staticData: { breadcrumb: 'Documentos' },
  component: ProjectDocumentsPage,
})
