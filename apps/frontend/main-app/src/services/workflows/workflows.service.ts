import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type {
  StatusCreateInput,
  StatusUpdateInput,
  Transition,
  Workflow,
  WorkflowDto,
} from './workflows.types'

const workflowPath = (projectId: string) => `/projects/${projectId}/workflow`

function toWorkflow(dto: WorkflowDto): Workflow {
  return {
    statuses: dto.statuses.map((status) => ({
      id: status.status_id,
      name: status.name,
      category: status.category,
      isInitial: status.is_initial,
      taskCount: status.task_count,
    })),
    transitions: dto.transitions.map((transition) => ({
      fromId: transition.from_status_id,
      toId: transition.to_status_id,
    })),
  }
}

/**
 * Workflow of a project: its statuses (in board order) and the allowed transitions.
 * Reading: any project role. Changing it: project admin (or organization admin).
 */
export const workflowsService = {
  getWorkflow: async (projectId: string, signal?: AbortSignal) =>
    toWorkflow(await domainApiClient.get<WorkflowDto>(workflowPath(projectId), { signal })),

  /** Added at the end of the workflow. */
  createStatus: (projectId: string, input: StatusCreateInput) =>
    domainApiClient.post<void>(`${workflowPath(projectId)}/statuses`, {
      name: input.name,
      category: input.category,
      is_initial: input.isInitial ?? false,
      connect_all: input.connectAll ?? true,
    }),

  updateStatus: (projectId: string, statusId: string, input: StatusUpdateInput) =>
    domainApiClient.patch<void>(`${workflowPath(projectId)}/statuses/${statusId}`, {
      ...(input.name !== undefined && { name: input.name }),
      ...(input.category !== undefined && { category: input.category }),
      ...(input.isInitial && { is_initial: true }),
    }),

  /** Its tasks are moved to `moveTasksTo` (required when it has tasks). */
  deleteStatus: (projectId: string, statusId: string, moveTasksTo?: string) =>
    domainApiClient.delete<void>(`${workflowPath(projectId)}/statuses/${statusId}`, {
      params: { move_tasks_to: moveTasksTo },
    }),

  /** Every status of the project, in the new order. */
  reorderStatuses: (projectId: string, statusIds: string[]) =>
    domainApiClient.put<void>(`${workflowPath(projectId)}/statuses/order`, {
      status_ids: statusIds,
    }),

  /** Replaces every transition of the project. */
  replaceTransitions: (projectId: string, transitions: Transition[]) =>
    domainApiClient.put<void>(`${workflowPath(projectId)}/transitions`, {
      transitions: transitions.map(({ fromId, toId }) => ({
        from_status_id: fromId,
        to_status_id: toId,
      })),
    }),
}
