import { useMutation, useQueryClient, type QueryKey } from '@tanstack/react-query'

import { toast } from '@/components/ui/toast'
import { homeKeys } from '@/hooks/queries/home/home.keys'
import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { getTaskErrorMessage, tasksService } from '@/services/tasks/tasks.service'
import type { Task, TaskCreateInput, TaskUpdateInput } from '@/services/tasks/tasks.types'
import { tasksKeys } from './tasks.keys'

const sameKey = (a: QueryKey, b: QueryKey) => JSON.stringify(a) === JSON.stringify(b)

const toastError = (error: unknown) =>
  toast.add({
    type: 'error',
    title: 'No se pudo completar la acción',
    description: getTaskErrorMessage(error),
  })

/**
 * A change in one task can show up anywhere in the project: lists and board columns,
 * its parent's progress, its children's parent. Refetch every task query of the project
 * (only the ones on screen are refetched right away), plus the project list (counts).
 */
function useInvalidateProjectTasks() {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()

  return (projectId: string, options?: { except?: QueryKey }) =>
    Promise.all([
      queryClient.invalidateQueries({
        queryKey: tasksKeys.all(organizationId, projectId),
        predicate: options?.except
          ? ({ queryKey }) => !sameKey(queryKey, options.except!)
          : undefined,
      }),
      queryClient.invalidateQueries({ queryKey: projectsKeys.lists() }),
      // My tasks, figures and activity on the home page
      queryClient.invalidateQueries({ queryKey: homeKeys.all }),
    ])
}

/** Errors are shown by the caller (the task form panel). */
export function useCreateTask(projectId: string) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidate = useInvalidateProjectTasks()

  return useMutation({
    mutationFn: (input: TaskCreateInput) => tasksService.createTask(projectId, input),
    meta: { inlineErrors: true },
    onSuccess: (task) => {
      queryClient.setQueryData(tasksKeys.detail(organizationId, projectId, task.number), task)
      return invalidate(projectId)
    },
  })
}

/**
 * Edits a task. Errors are reported with a toast, unless `inlineErrors` (a form
 * that shows them itself).
 */
export function useUpdateTask(projectId: string, options?: { inlineErrors?: boolean }) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidate = useInvalidateProjectTasks()

  return useMutation({
    mutationFn: ({ number, input }: { number: number; input: TaskUpdateInput }) =>
      tasksService.updateTask(projectId, number, input),
    // Task errors need their own messages (getTaskErrorMessage), not the global toast
    meta: { inlineErrors: true },
    onError: options?.inlineErrors ? undefined : toastError,
    onSuccess: (task: Task) => {
      queryClient.setQueryData(tasksKeys.detail(organizationId, projectId, task.number), task)
      return invalidate(projectId)
    },
  })
}

export function useDeleteTask(projectId: string) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidate = useInvalidateProjectTasks()

  return useMutation({
    mutationFn: (number: number) => tasksService.deleteTask(projectId, number),
    meta: { inlineErrors: true },
    onError: toastError,
    onSuccess: (_, number) => {
      // Not refetched (it would answer 404): its page navigates away
      const deleted = tasksKeys.detail(organizationId, projectId, number)
      return invalidate(projectId, { except: deleted }).then(() =>
        queryClient.removeQueries({ queryKey: deleted, exact: true, type: 'inactive' }),
      )
    },
  })
}
