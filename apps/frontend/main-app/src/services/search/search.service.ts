import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type {
  SemanticSearchRequest,
  SemanticSearchRequestDto,
  SemanticSearchResponse,
  SemanticSearchResponseDto,
  SemanticSearchResult,
  SemanticSearchResultDto,
} from './search.types'

function toResult(dto: SemanticSearchResultDto): SemanticSearchResult {
  return {
    chunkId: dto.chunk_id,
    sourceType: dto.source_type,
    similarity: dto.similarity,
    content: dto.content,
    metadata: dto.metadata,
    project: dto.project
      ? {
          projectId: dto.project.project_id,
          key: dto.project.key,
          name: dto.project.name,
        }
      : null,
    taskId: dto.task_id,
    taskKey: dto.task_key,
    commentId: dto.comment_id,
    document: dto.document
      ? {
          documentId: dto.document.document_id,
          title: dto.document.title,
        }
      : null,
  }
}

export const searchService = {
  async semantic(input: SemanticSearchRequest): Promise<SemanticSearchResponse> {
    const payload: SemanticSearchRequestDto = {
      query: input.query.trim(),
      source_types: input.sourceTypes,
      project_id: input.projectId || undefined,
      limit: input.limit,
    }
    const dto = await ragApiClient.post<SemanticSearchResponseDto>('/search', payload)
    return { results: dto.results.map(toResult) }
  },
}

export function getSearchErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    404: 'El proyecto seleccionado no existe o ya no está disponible.',
    503: 'La búsqueda semántica no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.',
  })
}
