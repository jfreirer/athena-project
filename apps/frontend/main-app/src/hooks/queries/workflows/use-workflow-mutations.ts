import { useMutation, useQueryClient } from '@tanstack/react-query'

import { tasksKeys } from '@/hooks/queries/tasks/tasks.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { workflowsService } from '@/services/workflows/workflows.service'
import type {
  StatusCreateInput,
  StatusUpdateInput,
  Transition,
} from '@/services/workflows/workflows.types'
import { workflowsKeys } from './workflows.keys'

/**
 * A workflow change can show up on every task of the project (status names and
 * categories, progress, moved tasks): refetch the workflow and the project's tasks.
 */
function useInvalidateWorkflow(projectId: string) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()

  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: workflowsKeys.detail(organizationId, projectId) }),
      queryClient.invalidateQueries({ queryKey: tasksKeys.all(organizationId, projectId) }),
    ])
}

const STATUS_NOT_FOUND = 'El estado ya no existe. Recarga la página.'

/** Errors are shown by the caller (the status panel). */
export function useCreateStatus(projectId: string) {
  const invalidate = useInvalidateWorkflow(projectId)
  return useMutation({
    mutationFn: (input: StatusCreateInput) => workflowsService.createStatus(projectId, input),
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useUpdateStatus(projectId: string, options?: { inlineErrors?: boolean }) {
  const invalidate = useInvalidateWorkflow(projectId)
  return useMutation({
    mutationFn: ({ statusId, input }: { statusId: string; input: StatusUpdateInput }) =>
      workflowsService.updateStatus(projectId, statusId, input),
    meta: {
      inlineErrors: options?.inlineErrors,
      errorMessages: {
        404: STATUS_NOT_FOUND,
        409: 'Ya hay un estado con ese nombre en el proyecto.',
      },
    },
    onSuccess: invalidate,
  })
}

/** Errors are shown by the caller (the delete dialog). */
export function useDeleteStatus(projectId: string) {
  const invalidate = useInvalidateWorkflow(projectId)
  return useMutation({
    mutationFn: ({ statusId, moveTasksTo }: { statusId: string; moveTasksTo?: string }) =>
      workflowsService.deleteStatus(projectId, statusId, moveTasksTo),
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useReorderStatuses(projectId: string) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  const invalidate = useInvalidateWorkflow(projectId)
  return useMutation({
    mutationFn: (statusIds: string[]) => workflowsService.reorderStatuses(projectId, statusIds),
    meta: {
      errorMessages: { 422: 'Los estados han cambiado mientras tanto. Recarga la página.' },
    },
    // Show the new order right away; the refetch confirms it (or restores it on error)
    onMutate: (statusIds) => {
      const key = workflowsKeys.detail(organizationId, projectId)
      queryClient.setQueryData(key, (workflow: { statuses: { id: string }[] } | undefined) =>
        workflow && {
          ...workflow,
          statuses: statusIds
            .map((id) => workflow.statuses.find((status) => status.id === id))
            .filter((status) => status !== undefined),
        },
      )
    },
    onSettled: invalidate,
  })
}

export function useReplaceTransitions(projectId: string) {
  const invalidate = useInvalidateWorkflow(projectId)
  return useMutation({
    mutationFn: (transitions: Transition[]) =>
      workflowsService.replaceTransitions(projectId, transitions),
    meta: {
      errorMessages: { 422: 'Los estados han cambiado mientras tanto. Recarga la página.' },
    },
    onSuccess: invalidate,
  })
}
