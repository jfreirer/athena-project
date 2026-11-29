/** What the form sends about the task being created or edited. */
export interface AssigneeSuggestionInput {
  type: 'task' | 'bug'
  title: string
  description: string | null
  /** When editing: the task itself is never a reference. */
  taskId: string | null
}

export interface AssigneeSuggestionReference {
  taskId: string
  projectId: string
  /** ATH-12 */
  key: string
  title: string
  similarity: number
}

export interface AssigneeCandidate {
  userId: string
  name: string
  /** Similar finished tasks this person had (the references are the closest ones). */
  similarTasks: number
  references: AssigneeSuggestionReference[]
}

export interface AssigneeSuggestion {
  /** Most likely first; empty when nobody finished a similar task. */
  candidates: AssigneeCandidate[]
}

/** `AssigneeSuggestion` in rag-api. */
export interface AssigneeSuggestionDto {
  candidates: {
    user_id: string
    name: string
    similar_tasks: number
    references: {
      task_id: string
      project_id: string
      key: string
      title: string
      similarity: number
    }[]
  }[]
}
