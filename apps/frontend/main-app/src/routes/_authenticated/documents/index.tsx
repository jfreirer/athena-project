import { createFileRoute } from '@tanstack/react-router'

import { ensurePermission } from '@/lib/auth/route-guards'
import { DocumentsPage } from '@/pages/documents/documents-page'

// Every member of the active organization reads the organization's documents (the
// "Miembro" role included); managing them (admins) is gated inside the page.
export const Route = createFileRoute('/_authenticated/documents/')({
  staticData: { breadcrumb: 'Documentación' },
  beforeLoad: ({ context }) => ensurePermission(context, 'organization:read'),
  component: DocumentsPage,
})
