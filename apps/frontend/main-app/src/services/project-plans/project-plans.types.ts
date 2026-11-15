import type { EstimateSuggestionDto } from '@/services/estimates/estimates.types'

export type DraftStatus = 'pending' | 'generating' | 'ready' | 'failed' | 'applied' | 'discarded'
export type DraftStage = 'searching' | 'reading' | 'planning' | 'estimating'

export interface ReferenceProjectDto {
  project_id: string
  key: string
  name: string
  score: number
  task_count: number
  estimate_minutes: number
  actual_minutes: number
}

export interface ProposedTaskDto {
  title: string
  description: string | null
  reference_keys: string[]
  estimate: EstimateSuggestionDto
}

export interface ProposedEpicDto {
  title: string
  description: string | null
  rationale: string | null
  reference_keys: string[]
  tasks: ProposedTaskDto[]
}

export interface DraftDto {
  project_plan_draft_id: string
  status: DraftStatus
  stage: DraftStage | null
  key: string
  name: string
  description: string
  references: ReferenceProjectDto[]
  proposal: { epics: ProposedEpicDto[] } | null
  project_id: string | null
  created_at: string
  finished_at: string | null
}

export interface ReferenceProject {
  projectId: string
  key: string
  name: string
  score: number
  taskCount: number
  estimateMinutes: number
  actualMinutes: number
}

export interface TaskReference {
  key: string
  number: number
  title: string
  projectId: string
  estimateMinutes: number | null
  actualMinutes: number
}

export interface ProposedTask {
  title: string
  description: string | null
  referenceKeys: string[]
  suggestedMinutes: number | null
  range: { min: number; max: number } | null
  /** Similar finished tasks the estimate comes from. */
  estimateReferences: TaskReference[]
}

export interface ProposedEpic {
  title: string
  description: string | null
  rationale: string | null
  referenceKeys: string[]
  tasks: ProposedTask[]
}

export interface Draft {
  id: string
  status: DraftStatus
  stage: DraftStage | null
  key: string
  name: string
  description: string
  references: ReferenceProject[]
  epics: ProposedEpic[] | null
  projectId: string | null
  createdAt: string
}

export interface DraftCreateInput {
  key: string
  name: string
  description: string
}

/** The reviewed planning sent to domain-api. */
export interface PlanInput {
  project: { key: string; name: string; description: string | null }
  epics: {
    title: string
    description: string | null
    tasks: { title: string; description: string | null; estimateMinutes: number | null }[]
  }[]
}

export const MIN_PLAN_DESCRIPTION = 50

export const isGenerating = (draft: Draft) =>
  draft.status === 'pending' || draft.status === 'generating'
