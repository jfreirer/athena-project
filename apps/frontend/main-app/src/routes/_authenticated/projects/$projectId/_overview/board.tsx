import { createFileRoute } from '@tanstack/react-router'

import { validateTaskSearch } from '@/lib/task-search'
import { ProjectBoardPage } from '@/pages/tasks/project-board-page'

export const Route = createFileRoute('/_authenticated/projects/$projectId/_overview/board')({
  staticData: { breadcrumb: 'Tablero' },
  validateSearch: validateTaskSearch,
  component: ProjectBoardPage,
})
