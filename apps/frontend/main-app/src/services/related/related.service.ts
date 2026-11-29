import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type { RelatedItems, RelatedItemsDto } from './related.types'

function toRelatedItems(dto: RelatedItemsDto): RelatedItems {
  return {
    indexed: dto.indexed,
    tasks: dto.tasks.map((task) => ({
      taskId: task.task_id,
      key: task.key,
      number: Number(task.key.split('-').pop()),
      title: task.title,
      projectId: task.project_id,
      projectKey: task.project_key,
      projectName: task.project_name,
      similarity: task.similarity,
    })),
    documents: dto.documents.map((document) => ({
      documentId: document.document_id,
      title: document.title,
      projectId: document.project_id,
      projectKey: document.project_key,
      projectName: document.project_name,
      taskKey: document.task_key,
      similarity: document.similarity,
    })),
  }
}

export const relatedService = {
  /** Similar tasks and documents of a saved work item (rag-api). Read only. */
  async get(projectId: string, taskId: string): Promise<RelatedItems> {
    const dto = await ragApiClient.get<RelatedItemsDto>(
      `/projects/${projectId}/tasks/${taskId}/related`,
      { signal: AbortSignal.timeout(10_000) },
    )
    return toRelatedItems(dto)
  },
}

export function getRelatedErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    503: 'Lo parecido no está disponible ahora mismo. Inténtalo más tarde.',
  })
}
