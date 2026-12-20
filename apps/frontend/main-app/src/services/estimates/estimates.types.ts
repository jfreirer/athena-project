export type EstimateConfidence = 'high' | 'medium' | 'low'

export interface EstimateSuggestionInput {
  type: 'task' | 'bug'
  title: string
  description?: string | null
  stepsToReproduce?: string | null
  environment?: string | null
  /** When editing: the task itself is never a reference. */
  taskId?: string
}

export interface EstimateReferenceDto {
  task_id: string
  key: string
  title: string
  project_id: string
  project_name: string
  type: string
  estimate_minutes: number | null
  actual_minutes: number
  similarity: number
}

export interface EstimateSuggestionDto {
  suggested_minutes: number | null
  range: { min: number; max: number } | null
  confidence: EstimateConfidence | null
  reason: 'not_enough_references' | null
  references: EstimateReferenceDto[]
}

export interface EstimateReference {
  taskId: string
  /** ATH-123 */
  key: string
  /** Number of the task in its project (for links). */
  number: number
  title: string
  projectId: string
  projectName: string
  estimateMinutes: number | null
  /** Real time logged, with its subtasks. */
  actualMinutes: number
  similarity: number
}

export interface EstimateSuggestion {
  /** Null: not enough similar finished tasks. */
  suggestedMinutes: number | null
  range: { min: number; max: number } | null
  confidence: EstimateConfidence | null
  references: EstimateReference[]
}
