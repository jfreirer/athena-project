/** `Mention` in rag-api: a task, or a comment on one, that names this item by its key. */
export interface MentionDto {
  task_id: string
  key: string
  title: string
  project_id: string
  project_key: string
  project_name: string
  excerpt: string
}

export interface Mention {
  taskId: string
  /** ATH-12 */
  key: string
  number: number
  title: string
  projectId: string
  projectKey: string
  projectName: string
  /** The text around the key. */
  excerpt: string
}
