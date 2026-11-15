import type { Comment, CommentDto, TaskEvent, TaskEventDto } from '@/services/comments/comments.types'
import type { ProjectRole } from '@/services/projects/projects.types'
import type { StatusCategory } from '@/services/workflows/workflows.types'
import type { Task, TaskDto, TaskType } from '@/services/tasks/tasks.types'

/** `HomeSummaryRead` in the domain API. */
export interface HomeSummaryDto {
  open_tasks: number
  in_progress_tasks: number
  overdue_tasks: number
  upcoming_tasks: number
  projects: number
  logged_minutes_week: number
  logged_minutes_prev_week: number
  week_start: string
}

/** Figures of the current user in the active organization. */
export interface HomeSummary {
  /** Assigned to the user and not done. */
  openTasks: number
  inProgressTasks: number
  /** Not done and past their due date. */
  overdueTasks: number
  /** Not done and due today or in the next 7 days. */
  upcomingTasks: number
  /** Projects the user is a member of. */
  projects: number
  /** Minutes logged this week (Monday to Sunday) and the week before. */
  loggedMinutesWeek: number
  loggedMinutesPrevWeek: number
  /** Monday of this week, `YYYY-MM-DD`. */
  weekStart: string
}

export interface ProjectRefDto {
  project_id: string
  key: string
  name: string
}

export interface ProjectRef {
  id: string
  key: string
  name: string
}

/** `HomeTaskRead` in the domain API. */
export interface HomeTaskDto extends TaskDto {
  project: ProjectRefDto
  project_role: ProjectRole | null
}

/** A task assigned to the user, with the project it belongs to. */
export interface HomeTask extends Task {
  project: ProjectRef
  /** Role of the user in the project: decides whether the task can be edited. */
  projectRole: ProjectRole | null
}

/** Filters of `GET /home/tasks`. */
export interface HomeTasksRequest {
  page: number
  pageSize: number
  /** Default: the unfinished ones (todo and in progress). */
  statusCategories?: StatusCategory[]
  /** Only unfinished tasks that are overdue or due in the next 7 days. */
  due?: 'overdue' | 'upcoming'
}

/** `HomeProjectRead` in the domain API. */
export interface HomeProjectDto {
  project_id: string
  key: string
  name: string
  description: string | null
  role: ProjectRole | null
  member_count: number
  total_tasks: number
  done_tasks: number
  my_open_tasks: number
}

export interface HomeProject {
  id: string
  key: string
  name: string
  description: string | null
  role: ProjectRole | null
  memberCount: number
  /** Tasks and bugs of the project, and those in a status of category done. */
  totalTasks: number
  doneTasks: number
  /** Assigned to the user and not done. */
  myOpenTasks: number
}

export interface TaskRefDto {
  task_id: string
  number: number
  identifier: string
  type: TaskType
  title: string
}

export interface TaskRef {
  id: string
  number: number
  identifier: string
  type: TaskType
  title: string
}

/** `HomeActivityRead` in the domain API. */
export interface HomeActivityDto {
  type: 'comment' | 'event'
  created_at: string
  project: ProjectRefDto
  task: TaskRefDto | null
  comment: CommentDto | null
  event: TaskEventDto | null
}

/** A comment or a history event in the projects the user can see. */
export type HomeActivityItem = {
  id: string
  createdAt: string
  project: ProjectRef
  /** Null: a comment on the project itself. */
  task: TaskRef | null
} & ({ type: 'comment'; comment: Comment } | { type: 'event'; event: TaskEvent })
