import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type {
  AssigneeSuggestion,
  AssigneeSuggestionDto,
  AssigneeSuggestionInput,
} from './assignees.types'

function toSuggestion(dto: AssigneeSuggestionDto): AssigneeSuggestion {
  return {
    candidates: dto.candidates.map((candidate) => ({
      userId: candidate.user_id,
      name: candidate.name,
      similarTasks: candidate.similar_tasks,
      references: candidate.references.map((reference) => ({
        taskId: reference.task_id,
        projectId: reference.project_id,
        key: reference.key,
        title: reference.title,
        similarity: reference.similarity,
      })),
    })),
  }
}

export const assigneesService = {
  /** People who finished similar tasks (rag-api). Never assigned by itself. */
  async suggest(projectId: string, input: AssigneeSuggestionInput): Promise<AssigneeSuggestion> {
    const dto = await ragApiClient.post<AssigneeSuggestionDto>(
      `/projects/${projectId}/assignee-suggestions`,
      {
        type: input.type,
        title: input.title,
        description: input.description || null,
        task_id: input.taskId,
      },
      // The rag-api is optional: a slow answer must not block the form
      { signal: AbortSignal.timeout(10_000) },
    )
    return toSuggestion(dto)
  },
}

export function getAssigneeErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    503: 'No se pudo calcular una sugerencia ahora mismo. Inténtalo más tarde.',
  })
}
