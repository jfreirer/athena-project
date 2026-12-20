import type { PageDto, SortOrder } from '@/lib/http/pagination'

/** What an item is: a project, a task (and its history), a comment or a document. */
export type IndexSourceType = 'project' | 'task' | 'task_history' | 'comment' | 'document'

export type IndexItemStatus = 'indexed' | 'pending' | 'failed' | 'not_indexed' | 'excluded'

/** What an exclusion covers; a project covers everything inside it. */
export type ExclusionScope = 'project' | 'task' | 'comment' | 'document'

/** Why an item is excluded: itself, or the task / project that contains it. */
export type ExcludedBy = 'self' | 'task' | 'project'

export interface IndexItemDto {
  source_type: IndexSourceType
  item_id: string
  title: string
  subtitle: string | null
  project_id: string | null
  project_key: string | null
  task_identifier: string | null
  status: IndexItemStatus
  chunk_count: number
  indexed_at: string | null
  source_updated_at: string | null
  last_error: string | null
  excluded_by: ExcludedBy | null
  exclusion_scope: ExclusionScope
}

export interface TypeSummaryDto {
  source_type: IndexSourceType
  total: number
  indexed: number
  pending: number
  failed: number
  not_indexed: number
  excluded: number
}

export interface IndexOverviewDto {
  types: TypeSummaryDto[]
  pending_jobs: number
  failed_jobs: number
  last_job_finished_at: string | null
}

export interface IndexItem {
  sourceType: IndexSourceType
  id: string
  title: string
  subtitle: string | null
  projectId: string | null
  /** Code of its project ("ATH") and of its task ("ATH-12"): none when it has none. */
  projectKey: string | null
  taskIdentifier: string | null
  status: IndexItemStatus
  chunkCount: number
  indexedAt: string | null
  sourceUpdatedAt: string | null
  lastError: string | null
  excludedBy: ExcludedBy | null
  exclusionScope: ExclusionScope
}

export interface TypeSummary {
  sourceType: IndexSourceType
  total: number
  indexed: number
  pending: number
  failed: number
  notIndexed: number
  excluded: number
}

export interface IndexOverview {
  types: TypeSummary[]
  pendingJobs: number
  failedJobs: number
  lastJobFinishedAt: string | null
}

/** What the list of items can be sorted by (`IndexItemSort` in the API). */
export const INDEX_SORT_FIELDS = ['type', 'title', 'scope', 'status', 'chunks', 'indexed_at'] as const
export type IndexItemSortField = (typeof INDEX_SORT_FIELDS)[number]

export interface IndexItemsRequest {
  /** Omitted: every type together. */
  sourceType?: IndexSourceType
  status?: IndexItemStatus
  search?: string
  /** Omitted: the most recently changed first. */
  sort?: IndexItemSortField
  order?: SortOrder
  page: number
  pageSize: number
}

export type IndexItemsPageDto = PageDto<IndexItemDto>
