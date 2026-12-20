import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type {
  EstimateSuggestion,
  EstimateSuggestionDto,
  EstimateSuggestionInput,
} from './estimates.types'

function toSuggestion(dto: EstimateSuggestionDto): EstimateSuggestion {
  return {
    suggestedMinutes: dto.suggested_minutes,
    range: dto.range,
    confidence: dto.confidence,
    references: dto.references.map((reference) => ({
      taskId: reference.task_id,
      key: reference.key,
      number: Number(reference.key.split('-').pop()),
      title: reference.title,
      projectId: reference.project_id,
      projectName: reference.project_name,
      estimateMinutes: reference.estimate_minutes,
      actualMinutes: reference.actual_minutes,
      similarity: reference.similarity,
    })),
  }
}

export const estimatesService = {
  /** Suggested estimate from similar finished tasks (rag-api). Never applied by itself. */
  async suggest(projectId: string, input: EstimateSuggestionInput): Promise<EstimateSuggestion> {
    const dto = await ragApiClient.post<EstimateSuggestionDto>(
      `/projects/${projectId}/estimate-suggestions`,
      {
        type: input.type,
        title: input.title,
        description: input.description || null,
        steps_to_reproduce: input.type === 'bug' ? input.stepsToReproduce || null : null,
        environment: input.type === 'bug' ? input.environment || null : null,
        task_id: input.taskId,
      },
      // The rag-api is optional: a slow answer must not block the form
      { signal: AbortSignal.timeout(10_000) },
    )
    return toSuggestion(dto)
  },
}

export function getEstimateErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    503: 'No se pudo calcular una sugerencia ahora mismo. Inténtalo más tarde.',
  })
}
