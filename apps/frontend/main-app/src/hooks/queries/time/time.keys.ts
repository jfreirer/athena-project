import { tasksKeys } from '@/hooks/queries/tasks/tasks.keys'
import type { TimeRange } from '@/services/time/time.types'

/**
 * Under the project's task keys: any task change (or deletion) also refreshes the time
 * queries, and invalidating the tasks after logging time refreshes the totals.
 */
export const timeKeys = {
  task: (organizationId: string | null, projectId: string, number: number) =>
    [...tasksKeys.all(organizationId, projectId), 'time', number] as const,
  report: (organizationId: string | null, projectId: string, range: TimeRange) =>
    [...tasksKeys.all(organizationId, projectId), 'time-report', range.from, range.to] as const,
}
