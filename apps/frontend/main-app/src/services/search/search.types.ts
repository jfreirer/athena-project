export type SemanticSourceType = 'document' | 'project' | 'task' | 'comment' | 'task_history'

export interface SemanticSearchRequestDto {
  query: string
  source_types?: SemanticSourceType[]
  project_id?: string
  limit: number
}

export interface SemanticProjectRefDto {
  project_id: string
  key: string
  name: string
}

export interface SemanticDocumentRefDto {
  document_id: string
  title: string
}

export interface SemanticSearchResultDto {
  chunk_id: string
  source_type: SemanticSourceType
  similarity: number
  content: string
  metadata: Record<string, unknown>
  project: SemanticProjectRefDto | null
  task_id: string | null
  task_key: string | null
  comment_id: string | null
  document: SemanticDocumentRefDto | null
}

export interface SemanticSearchResponseDto {
  results: SemanticSearchResultDto[]
}

export interface SemanticSearchRequest {
  query: string
  sourceTypes?: SemanticSourceType[]
  projectId?: string | null
  limit: number
}

export interface SemanticProjectRef {
  projectId: string
  key: string
  name: string
}

export interface SemanticDocumentRef {
  documentId: string
  title: string
}

export interface SemanticSearchResult {
  chunkId: string
  sourceType: SemanticSourceType
  similarity: number
  content: string
  metadata: Record<string, unknown>
  project: SemanticProjectRef | null
  taskId: string | null
  taskKey: string | null
  commentId: string | null
  document: SemanticDocumentRef | null
}

export interface SemanticSearchResponse {
  results: SemanticSearchResult[]
}
