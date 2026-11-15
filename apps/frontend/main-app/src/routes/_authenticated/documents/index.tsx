import { createFileRoute } from '@tanstack/react-router'

import { DocumentsPage } from '@/pages/documents/documents-page'

// Every member of the active organization reads the organization's documents;
// managing them (organization admins) is gated inside the page.
export const Route = createFileRoute('/_authenticated/documents/')({
  staticData: { breadcrumb: 'Documentación' },
  component: DocumentsPage,
})
