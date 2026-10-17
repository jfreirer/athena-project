/** `StatusCategory` in the domain API: what a status means, whatever its name. */
export type StatusCategory = 'todo' | 'in_progress' | 'done'

/** `WorkflowStatusRead` in the domain API. */
export interface WorkflowStatusDto {
  status_id: string
  name: string
  category: StatusCategory
  position: number
  is_initial: boolean
  task_count: number
  created_at: string
  updated_at: string
}

/** `StatusRead` in the domain API (create/update responses). */
export type StatusDto = Omit<WorkflowStatusDto, 'task_count'>

export interface TransitionDto {
  from_status_id: string
  to_status_id: string
}

/** `WorkflowRead` in the domain API. */
export interface WorkflowDto {
  statuses: WorkflowStatusDto[]
  transitions: TransitionDto[]
}

export interface WorkflowStatus {
  id: string
  name: string
  category: StatusCategory
  /** New tasks start here. Exactly one per project. */
  isInitial: boolean
  /** Tasks currently in this status. */
  taskCount: number
}

export interface Transition {
  fromId: string
  toId: string
}

export interface Workflow {
  /** In board order. */
  statuses: WorkflowStatus[]
  /** Allowed status changes. */
  transitions: Transition[]
}

export interface StatusCreateInput {
  name: string
  category: StatusCategory
  isInitial?: boolean
  /** Allow moving between the new status and every existing one (both ways). */
  connectAll?: boolean
}

/** `isInitial` only accepts true: making another status initial unsets the current one. */
export interface StatusUpdateInput {
  name?: string
  category?: StatusCategory
  isInitial?: true
}
