import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import { toPage, toPageParams, type Page } from '@/lib/http/pagination'
import type {
  ExclusionScope,
  IndexItem,
  IndexItemDto,
  IndexItemsPageDto,
  IndexItemsRequest,
  IndexOverview,
  IndexOverviewDto,
  IndexSourceType,
  TypeSummary,
  TypeSummaryDto,
} from './indexing.types'

const toItem = (dto: IndexItemDto): IndexItem => ({
  sourceType: dto.source_type,
  id: dto.item_id,
  title: dto.title,
  subtitle: dto.subtitle,
  projectId: dto.project_id,
  projectKey: dto.project_key,
  taskIdentifier: dto.task_identifier,
  status: dto.status,
  chunkCount: dto.chunk_count,
  indexedAt: dto.indexed_at,
  sourceUpdatedAt: dto.source_updated_at,
  lastError: dto.last_error,
  excludedBy: dto.excluded_by,
  exclusionScope: dto.exclusion_scope,
})

const toSummary = (dto: TypeSummaryDto): TypeSummary => ({
  sourceType: dto.source_type,
  total: dto.total,
  indexed: dto.indexed,
  pending: dto.pending,
  failed: dto.failed,
  notIndexed: dto.not_indexed,
  excluded: dto.excluded,
})

export const indexingService = {
  async overview(signal?: AbortSignal): Promise<IndexOverview> {
    const dto = await ragApiClient.get<IndexOverviewDto>('/indexing/overview', { signal })
    return {
      types: dto.types.map(toSummary),
      pendingJobs: dto.pending_jobs,
      failedJobs: dto.failed_jobs,
      lastJobFinishedAt: dto.last_job_finished_at,
    }
  },

  async items(request: IndexItemsRequest, signal?: AbortSignal): Promise<Page<IndexItem>> {
    const dto = await ragApiClient.get<IndexItemsPageDto>('/indexing/items', {
      params: {
        ...toPageParams(request),
        source_type: request.sourceType,
        status: request.status,
        search: request.search?.trim() || undefined,
        sort: request.sort,
        order: request.sort ? request.order : undefined,
      },
      signal,
    })
    return toPage(dto, toItem)
  },

  /** Queues one item to be indexed again; resolves to how many jobs were queued. */
  async reindex(sourceType: IndexSourceType, itemId: string): Promise<number> {
    const response = await ragApiClient.post<{ queued: number }>('/indexing/reindex', {
      source_type: sourceType,
      item_id: itemId,
    })
    return response.queued
  },

  /** Queues the selected items; the excluded and the already queued are skipped. */
  async reindexMany(
    items: { sourceType: IndexSourceType; id: string }[],
  ): Promise<{ queued: number; skipped: number }> {
    return ragApiClient.post<{ queued: number; skipped: number }>('/indexing/reindex-batch', {
      items: items.map((item) => ({ source_type: item.sourceType, item_id: item.id })),
    })
  },

  /** Queues everything not indexed yet or whose last job failed. */
  async reindexPending(sourceType?: IndexSourceType): Promise<number> {
    const response = await ragApiClient.post<{ queued: number }>('/indexing/reindex-pending', {
      source_type: sourceType ?? null,
    })
    return response.queued
  },

  async exclude(scope: ExclusionScope, sourceId: string): Promise<void> {
    await ragApiClient.post('/indexing/exclusions', { scope, source_id: sourceId })
  },

  /** Brings an excluded item back; resolves to how many jobs were queued. */
  async include(scope: ExclusionScope, sourceId: string): Promise<number> {
    const response = await ragApiClient.delete<{ queued: number }>(
      `/indexing/exclusions/${scope}/${sourceId}`,
    )
    return response.queued
  },
}

export function getIndexingErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    404: 'El elemento ya no existe. Actualiza la página.',
    409: 'El elemento está excluido del índice. Vuelve a incluirlo antes de reindexarlo.',
  })
}
