import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type { Suggestion, SuggestionDto, SuggestionRating } from './bug-resolution.types'

function toSuggestion(dto: SuggestionDto): Suggestion {
  return {
    id: dto.bug_resolution_suggestion_id,
    status: dto.status,
    stage: dto.stage,
    similarBugs: dto.similar_bugs.map((bug) => ({
      taskId: bug.task_id,
      key: bug.key,
      number: Number(bug.key.split('-').pop()),
      title: bug.title,
      projectId: bug.project_id,
      projectName: bug.project_name,
      similarity: bug.similarity,
      resolution: bug.resolution,
      rootCause: bug.root_cause,
      resolutionSummary: bug.resolution_summary,
      fixedInVersion: bug.fixed_in_version,
      closedAt: bug.closed_at,
    })),
    proposals: dto.proposals.map((proposal) => ({
      title: proposal.title,
      probableCause: proposal.probable_cause,
      steps: proposal.steps,
      confidence: proposal.confidence,
      referenceKeys: proposal.reference_keys,
    })),
    requestedBy: dto.requested_by && (dto.requested_by.full_name || dto.requested_by.email),
    myRating: dto.my_feedback?.rating ?? null,
    createdAt: dto.created_at,
  }
}

const basePath = (projectId: string, number: number) =>
  `/projects/${projectId}/tasks/${number}/resolution-suggestions`

export const bugResolutionService = {
  async list(projectId: string, number: number): Promise<Suggestion[]> {
    const dtos = await ragApiClient.get<SuggestionDto[]>(basePath(projectId, number))
    return dtos.map(toSuggestion)
  },
  async get(projectId: string, number: number, id: string): Promise<Suggestion> {
    return toSuggestion(await ragApiClient.get<SuggestionDto>(`${basePath(projectId, number)}/${id}`))
  },
  /** Queues new proposals (or returns the last ones if the bug has not changed). */
  async request(projectId: string, number: number, force = false): Promise<Suggestion> {
    return toSuggestion(
      await ragApiClient.post<SuggestionDto>(basePath(projectId, number), { force }),
    )
  },
  async rate(projectId: string, number: number, id: string, rating: SuggestionRating) {
    return toSuggestion(
      await ragApiClient.put<SuggestionDto>(`${basePath(projectId, number)}/${id}/feedback`, {
        rating,
      }),
    )
  },
}

export function getBugResolutionErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    409: 'Solo se proponen soluciones para bugs sin resolver.',
    429: 'Has pedido demasiadas propuestas en la última hora. Inténtalo más tarde.',
    503: 'Las propuestas no están disponibles en este momento. Inténtalo más tarde.',
  })
}
