export type AssistantMessageRole = 'user' | 'assistant'
export type AssistantSourceType = 'document' | 'project' | 'task' | 'comment' | 'task_history'

export interface AssistantSourceDto {
  source_type: AssistantSourceType
  similarity: number
  content: string
  metadata: Record<string, unknown>
  project_id: string | null
  task_id: string | null
  task_key: string | null
  comment_id: string | null
  document_id: string | null
}

export interface AssistantQueryResponseDto {
  content: string
  sources: AssistantSourceDto[]
  model: string | null
  input_tokens: number | null
  output_tokens: number | null
}

export interface AssistantSource {
  sourceType: AssistantSourceType
  similarity: number
  content: string
  metadata: Record<string, unknown>
  projectId: string | null
  taskId: string | null
  taskKey: string | null
  commentId: string | null
  documentId: string | null
}

/** A previous turn sent along with a question (nothing is stored on the server). */
export interface AssistantHistoryMessage {
  role: AssistantMessageRole
  content: string
}

export interface AssistantQueryInput {
  query: string
  projectId?: string | null
  history?: AssistantHistoryMessage[]
}

export interface AssistantQueryResponse {
  content: string
  sources: AssistantSource[]
  model: string | null
  inputTokens: number | null
  outputTokens: number | null
}
