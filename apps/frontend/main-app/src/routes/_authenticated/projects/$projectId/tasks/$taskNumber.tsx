import { createFileRoute } from '@tanstack/react-router'

import { TaskBreadcrumb } from '@/pages/tasks/task-breadcrumb'
import { tabSearch } from '@/hooks/use-url-tab'
import { TaskDetailPage } from '@/pages/tasks/task-detail-page'
import { TASK_TABS } from '@/pages/tasks/task-tabs'

// An epic, task or subtask by its number (ATH-12 -> /tasks/12)
export const Route = createFileRoute('/_authenticated/projects/$projectId/tasks/$taskNumber')({
  staticData: { breadcrumb: TaskBreadcrumb },
  validateSearch: tabSearch(TASK_TABS),
  component: TaskDetailRoute,
})

function TaskDetailRoute() {
  const { projectId, taskNumber } = Route.useParams()
  return <TaskDetailPage key={taskNumber} projectId={projectId} taskNumber={taskNumber} />
}
