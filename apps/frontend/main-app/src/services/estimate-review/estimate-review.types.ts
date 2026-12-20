export type EstimateDirection = 'below' | 'above'

export interface EstimateRange {
  min: number
  max: number
}

/** `TaskEstimateReview` in rag-api. */
export interface TaskEstimateReviewDto {
  reviewable: boolean
  reason: 'not_finished' | 'not_indexed' | 'not_enough_references' | null
  estimate_minutes: number | null
  actual_minutes: number | null
  range: EstimateRange | null
  flagged: boolean
  direction: EstimateDirection | null
}

export interface TaskEstimateReview {
  reviewable: boolean
  reason: TaskEstimateReviewDto['reason']
  estimateMinutes: number | null
  actualMinutes: number | null
  range: EstimateRange | null
  flagged: boolean
  direction: EstimateDirection | null
}

/** `FlaggedTask` in rag-api. */
export interface FlaggedTaskDto {
  task_id: string
  key: string
  title: string
  project_id: string
  project_name: string
  estimate_minutes: number
  actual_minutes: number
  range: EstimateRange
  direction: EstimateDirection
}

/** `ProjectEstimateReview` in rag-api. */
export interface ProjectEstimateReviewDto {
  checked: number
  flagged: FlaggedTaskDto[]
}

export interface FlaggedTask {
  taskId: string
  /** ATH-12 */
  key: string
  number: number
  title: string
  projectId: string
  projectName: string
  estimateMinutes: number
  actualMinutes: number
  range: EstimateRange
  direction: EstimateDirection
}

export interface ProjectEstimateReview {
  checked: number
  flagged: FlaggedTask[]
}
