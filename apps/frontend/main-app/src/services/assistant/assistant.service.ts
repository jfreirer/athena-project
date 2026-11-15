import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type {
  AssistantQueryInput,
  AssistantQueryResponse,
  AssistantQueryResponseDto,
  AssistantSource,
  AssistantSourceDto,
} from './assistant.types'

const toSource = (dto: AssistantSourceDto): AssistantSource => ({
  sourceType: dto.source_type,
  similarity: dto.similarity,
  content: dto.content,
  metadata: dto.metadata,
  projectId: dto.project_id,
  taskId: dto.task_id,
  taskKey: dto.task_key,
  commentId: dto.comment_id,
  documentId: dto.document_id,
})

export const assistantService = {
  /** Question to the assistant: the previous turns travel in the request and nothing is stored. */
  async query(input: AssistantQueryInput): Promise<AssistantQueryResponse> {
    const dto = await ragApiClient.post<AssistantQueryResponseDto>('/assistant/query', {
      query: input.query,
      project_id: input.projectId || undefined,
      history: input.history ?? [],
    })
    return {
      content: dto.content,
      sources: dto.sources.map(toSource),
      model: dto.model,
      inputTokens: dto.input_tokens,
      outputTokens: dto.output_tokens,
    }
  },
}

export function getAssistantErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    404: 'No se encontró el proyecto seleccionado.',
    503: 'El asistente no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.',
  })
}
