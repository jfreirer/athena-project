import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type { ProjectDto } from '@/services/projects/projects.types'
import type { Draft, DraftCreateInput, DraftDto, PlanInput } from './project-plans.types'

function toDraft(dto: DraftDto): Draft {
  return {
    id: dto.project_plan_draft_id,
    status: dto.status,
    stage: dto.stage,
    key: dto.key,
    name: dto.name,
    description: dto.description,
    references: dto.references.map((reference) => ({
      projectId: reference.project_id,
      key: reference.key,
      name: reference.name,
      score: reference.score,
      taskCount: reference.task_count,
      estimateMinutes: reference.estimate_minutes,
      actualMinutes: reference.actual_minutes,
    })),
    epics:
      dto.proposal?.epics.map((epic) => ({
        title: epic.title,
        description: epic.description,
        rationale: epic.rationale,
        referenceKeys: epic.reference_keys,
        tasks: epic.tasks.map((task) => ({
          title: task.title,
          description: task.description,
          referenceKeys: task.reference_keys,
          suggestedMinutes: task.estimate.suggested_minutes,
          range: task.estimate.range,
          estimateReferences: task.estimate.references.map((reference) => ({
            key: reference.key,
            number: Number(reference.key.split('-').pop()),
            title: reference.title,
            projectId: reference.project_id,
            estimateMinutes: reference.estimate_minutes,
            actualMinutes: reference.actual_minutes,
          })),
        })),
      })) ?? null,
    projectId: dto.project_id,
    createdAt: dto.created_at,
  }
}

function toPlanBody(plan: PlanInput) {
  return {
    project: plan.project,
    epics: plan.epics.map((epic) => ({
      title: epic.title,
      description: epic.description,
      tasks: epic.tasks.map((task) => ({
        title: task.title,
        description: task.description,
        estimate_minutes: task.estimateMinutes,
      })),
    })),
  }
}

export const projectPlansService = {
  /** Queues a planning proposal (rag-api). */
  create: async (input: DraftCreateInput) =>
    toDraft(await ragApiClient.post<DraftDto>('/project-plan-drafts', input)),
  /** The user's drafts still open (generating, ready or failed), newest first. */
  listOpen: async () =>
    (await ragApiClient.get<DraftDto[]>('/project-plan-drafts')).map(toDraft),
  get: async (draftId: string) =>
    toDraft(await ragApiClient.get<DraftDto>(`/project-plan-drafts/${draftId}`)),
  discard: async (draftId: string) =>
    toDraft(await ragApiClient.post<DraftDto>(`/project-plan-drafts/${draftId}/discard`)),
  markApplied: async (draftId: string, projectId: string, plan: PlanInput) =>
    toDraft(
      await ragApiClient.post<DraftDto>(`/project-plan-drafts/${draftId}/applied`, {
        project_id: projectId,
        applied_plan: toPlanBody(plan),
      }),
    ),
  /** Creates the project with its epics and tasks in one go (domain-api). */
  apply: async (plan: PlanInput) =>
    domainApiClient.post<ProjectDto>('/projects/from-plan', toPlanBody(plan)),
}

export function getPlanErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    404: 'La propuesta ya no existe.',
    429: 'Has pedido demasiadas propuestas en la última hora. Inténtalo más tarde.',
    503: 'Las propuestas no están disponibles en este momento. Inténtalo más tarde.',
  })
}
