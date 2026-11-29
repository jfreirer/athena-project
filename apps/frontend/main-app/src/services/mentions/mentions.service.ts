import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import type { Mention, MentionDto } from './mentions.types'

export const mentionsService = {
  /** Tasks and comments that name a work item by its key (rag-api). Read only. */
  async list(projectId: string, taskId: string): Promise<Mention[]> {
    const dtos = await ragApiClient.get<MentionDto[]>(
      `/projects/${projectId}/tasks/${taskId}/mentions`,
      { signal: AbortSignal.timeout(10_000) },
    )
    return dtos.map((dto) => ({
      taskId: dto.task_id,
      key: dto.key,
      number: Number(dto.key.split('-').pop()),
      title: dto.title,
      projectId: dto.project_id,
      projectKey: dto.project_key,
      projectName: dto.project_name,
      excerpt: dto.excerpt,
    }))
  },
}
