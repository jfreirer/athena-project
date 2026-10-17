import { createFileRoute } from '@tanstack/react-router'

/** Groups the project list and the project detail under the "Proyectos" breadcrumb. */
export const Route = createFileRoute('/_authenticated/projects')({
  staticData: { breadcrumb: 'Proyectos' },
})
