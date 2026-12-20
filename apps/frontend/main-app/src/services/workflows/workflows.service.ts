import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type { Workflow, WorkflowDto } from './workflows.types'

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
 * Workflow of a project: its statuses (in board order) and the allowed transitions. It is the
 * same for every project and nobody changes it.
 */
export const workflowsService = {
  getWorkflow: async (projectId: string, signal?: AbortSignal) =>
    toWorkflow(await domainApiClient.get<WorkflowDto>(workflowPath(projectId), { signal })),
}
