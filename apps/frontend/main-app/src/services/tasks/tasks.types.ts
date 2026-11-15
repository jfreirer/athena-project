import type { StatusCategory } from '@/services/workflows/workflows.types'

export type TaskType = 'epic' | 'task' | 'bug' | 'subtask'
export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent'
/** Impact of a bug, independent of its priority. */
export type BugSeverity = 'blocker' | 'critical' | 'major' | 'minor' | 'trivial'

/** How a bug was closed. */
export type BugResolution =
  | 'fixed'
  | 'duplicate'
  | 'cannot_reproduce'
  | 'wont_fix'
  | 'works_as_designed'

/** `TaskStatusRead` in the domain API: a status of the project's workflow. */
export interface TaskStatusDto {
  status_id: string
  name: string
  category: StatusCategory
}

export interface TaskStatusRef {
  id: string
  name: string
  category: StatusCategory
}

/** `BugDetailsRead` in the domain API. */
export interface BugDetailsDto {
  severity: BugSeverity
  steps_to_reproduce: string | null
  environment: string | null
  affected_version: string | null
  resolution: BugResolution | null
  root_cause: string | null
  resolution_summary: string | null
  fixed_in_version: string | null
}

export interface BugDetails {
  severity: BugSeverity
  stepsToReproduce: string | null
  /** Browser, OS, device, deployment... */
  environment: string | null
  affectedVersion: string | null
  /** How it was resolved (all null: not documented). */
  resolution: BugResolution | null
  rootCause: string | null
  /** What was done to resolve it. */
  resolutionSummary: string | null
  fixedInVersion: string | null
}

/** `TaskUserRead` in the domain API. */
export interface TaskUserDto {
  user_id: string
  email: string
  full_name: string | null
}

/** `TaskParentRead` in the domain API: the epic of a task/bug or the task/bug of a subtask. */
export interface TaskParentDto {
  task_id: string
  number: number
  identifier: string
  type: TaskType
  title: string
  status: TaskStatusDto
}

/** `TaskRead` in the domain API. */
export interface TaskDto {
  task_id: string
  project_id: string
  number: number
  identifier: string
  type: TaskType
  title: string
  description: string | null
  status: TaskStatusDto
  priority: TaskPriority
  due_date: string | null
  parent: TaskParentDto | null
  assignee: TaskUserDto | null
  bug: BugDetailsDto | null
  child_count: number
  done_child_count: number
  estimate_minutes: number | null
  total_estimate_minutes: number | null
  logged_minutes: number
  comment_count: number
  created_by: string | null
  updated_by: string | null
  created_at: string
  updated_at: string
}

export interface TaskUser {
  id: string
  email: string
  fullName: string | null
}

export interface TaskParent {
  id: string
  number: number
  identifier: string
  type: TaskType
  title: string
  status: TaskStatusRef
}

export interface Task {
  id: string
  /** Number in the project: addresses the task in the API and in the URL. */
  number: number
  /** `<project key>-<number>`, e.g. ATH-12. */
  identifier: string
  type: TaskType
  title: string
  description: string | null
  status: TaskStatusRef
  priority: TaskPriority
  /** `YYYY-MM-DD`. */
  dueDate: string | null
  parent: TaskParent | null
  assignee: TaskUser | null
  /** Only for bugs. */
  bug: BugDetails | null
  /** Direct children: tasks/bugs of an epic, subtasks of a task/bug. */
  childCount: number
  /** Children in a status of category done. */
  doneChildCount: number
  /** Own estimate in minutes (tasks and bugs only). */
  estimateMinutes: number | null
  /** Its estimate; for an epic, the sum of its tasks and bugs. */
  totalEstimateMinutes: number | null
  /** Time logged on it and everything below it, in minutes. */
  loggedMinutes: number
  /** Comments on the item itself. */
  commentCount: number
  /** Reporter. */
  createdBy: string | null
  createdAt: string
  updatedAt: string
}

/** Filters of `GET /projects/{id}/tasks`. Lists match any of their values. */
export interface TaskFilters {
  types?: TaskType[]
  /** Any of these workflow statuses. */
  statusIds?: string[]
  /** Statuses of any of these categories (e.g. todo + in_progress: open work). */
  statusCategories?: StatusCategory[]
  /** Bugs of any of these severities. */
  severities?: BugSeverity[]
  assigneeId?: string
  /** Only tasks without assignee (ignored with `assigneeId`). */
  unassigned?: boolean
  /** Children of this task/epic (its number). */
  parentNumber?: number
  /** Only items without parent, e.g. tasks outside any epic. */
  withoutParent?: boolean
  /** Title contains it, or the task number (12, #12, ATH-12). */
  search?: string
}

/** Fields the task list can be sorted by (`TaskSort` in the API). Default: number. */
export type TaskSortField =
  | 'number'
  | 'title'
  | 'type'
  | 'status'
  | 'priority'
  | 'assignee'
  | 'due_date'
  | 'logged'
  | 'estimate'

export interface TasksRequest extends TaskFilters {
  page: number
  pageSize: number
  sort?: TaskSortField
  order?: 'asc' | 'desc'
}

/** Body of `POST /projects/{id}/tasks`. */
export interface TaskCreateInput {
  type: TaskType
  title: string
  description?: string | null
  /** A status of the project's workflow; by default its initial status. */
  statusId?: string
  priority?: TaskPriority
  dueDate?: string | null
  /** Epic of a task/bug (optional) or task/bug of a subtask (required). */
  parentNumber?: number | null
  /** Must be a member of the project. */
  assigneeId?: string | null
  /** Tasks and bugs only, in minutes (`null` clears it). */
  estimateMinutes?: number | null
  /** Only for bugs. */
  bug?: Partial<BugDetails>
}

/**
 * Body of `PATCH /projects/{id}/tasks/{number}`: `null` clears the field. Type is fixed.
 * A new `statusId` must be reachable through a transition of the workflow (409 otherwise).
 */
export type TaskUpdateInput = Partial<Omit<TaskCreateInput, 'type'>>
