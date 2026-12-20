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
}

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
