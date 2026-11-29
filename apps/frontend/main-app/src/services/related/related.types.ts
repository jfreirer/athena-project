/** `RelatedTask` in rag-api: a similar task. */
export interface RelatedTaskDto {
  task_id: string
  key: string
  title: string
  project_id: string
  project_key: string
  project_name: string
  status_category: string
  similarity: number
}

/** `RelatedDocument` in rag-api: a similar document. */
export interface RelatedDocumentDto {
  document_id: string
  title: string
  project_id: string | null
  project_key: string | null
  project_name: string | null
  task_key: string | null
  similarity: number
}

/** `RelatedItems` in rag-api. */
export interface RelatedItemsDto {
  indexed: boolean
  tasks: RelatedTaskDto[]
  documents: RelatedDocumentDto[]
}

export interface RelatedTask {
  taskId: string
  /** ATH-12 */
  key: string
  number: number
  title: string
  projectId: string
  projectKey: string
  projectName: string
  similarity: number
}

export interface RelatedDocument {
  documentId: string
  title: string
  /** Null: organization document. */
  projectId: string | null
  projectKey: string | null
  projectName: string | null
  /** ATH-12, when the document belongs to a work item. */
  taskKey: string | null
  similarity: number
}

export interface RelatedItems {
  /** False while the task is not indexed yet (a minute after it is saved). */
  indexed: boolean
  tasks: RelatedTask[]
  documents: RelatedDocument[]
}
