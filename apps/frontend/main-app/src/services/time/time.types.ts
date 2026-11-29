import type { TaskType } from '@/services/tasks/tasks.types'

export interface TimeUserDto {
  user_id: string
  email: string
  full_name: string | null
}

export interface TimeTaskDto {
  task_id: string
  number: number
  identifier: string
  type: TaskType
  title: string
}

/** `TimeEntryRead` in the domain API. */
export interface TimeEntryDto {
  time_entry_id: string
  task: TimeTaskDto
  user: TimeUserDto
  work_date: string
  minutes: number
  comment: string | null
  created_at: string
  updated_at: string
}

export interface TimeUser {
  id: string
  email: string
  fullName: string | null
}

export interface TimeTask {
  id: string
  number: number
  identifier: string
  type: TaskType
  title: string
}

export interface TimeEntry {
  id: string
  /** The task it was logged on: the item itself or something below it. */
  task: TimeTask
  user: TimeUser
  /** `YYYY-MM-DD`. */
  workDate: string
  minutes: number
  comment: string | null
}

/** `TaskTimeRead`: entries of a task and of everything below it, newest first. */
export interface TaskTime {
  entries: TimeEntry[]
  totalMinutes: number
}

/** Body of `POST .../tasks/{n}/time` (always logged as the current user). */
export interface TimeEntryInput {
  workDate: string
  /** 1 minute to 24 hours. */
  minutes: number
  comment: string | null
}

/** `TimeReportRead` in the domain API. */
export interface TimeReportDto {
  date_from: string | null
  date_to: string | null
  total_minutes: number
  entry_count: number
  estimate_minutes: number
  logged_on_estimated_minutes: number
  by_epic: { epic: TimeTaskDto | null; estimate_minutes: number; logged_minutes: number }[]
  by_user: { user: TimeUserDto; minutes: number }[]
  by_week: { week_start: string; minutes: number }[]
  by_user_week: { user: TimeUserDto; week_start: string; minutes: number }[]
}

export interface TimeReport {
  totalMinutes: number
  entryCount: number
  /** Estimates of every task and bug of the project (whatever the dates). */
  estimateMinutes: number
  /** Logged in the period on estimated tasks/bugs: compare it with `estimateMinutes`. */
  loggedOnEstimatedMinutes: number
  /** `epic: null`: work outside any epic. */
  byEpic: { epic: TimeTask | null; estimateMinutes: number; loggedMinutes: number }[]
  byUser: { user: TimeUser; minutes: number }[]
  /** Every week of the period (Monday), even empty ones. */
  byWeek: { weekStart: string; minutes: number }[]
  /** Time of each person in each week with entries. */
  byUserWeek: { user: TimeUser; weekStart: string; minutes: number }[]
}

/** Period of the report, both ends included (`YYYY-MM-DD`); open when omitted. */
export interface TimeRange {
  from?: string
  to?: string
}
