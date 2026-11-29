import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type {
  TaskTime,
  TimeEntry,
  TimeEntryDto,
  TimeEntryInput,
  TimeRange,
  TimeReport,
  TimeReportDto,
  TimeTask,
  TimeTaskDto,
  TimeUser,
  TimeUserDto,
} from './time.types'

const toUser = (dto: TimeUserDto): TimeUser => ({
  id: dto.user_id,
  email: dto.email,
  fullName: dto.full_name,
})

const toTask = (dto: TimeTaskDto): TimeTask => ({
  id: dto.task_id,
  number: dto.number,
  identifier: dto.identifier,
  type: dto.type,
  title: dto.title,
})

const toEntry = (dto: TimeEntryDto): TimeEntry => ({
  id: dto.time_entry_id,
  task: toTask(dto.task),
  user: toUser(dto.user),
  workDate: dto.work_date,
  minutes: dto.minutes,
  comment: dto.comment,
})

const toBody = (input: Partial<TimeEntryInput>) => ({
  ...(input.workDate !== undefined && { work_date: input.workDate }),
  ...(input.minutes !== undefined && { minutes: input.minutes }),
  ...(input.comment !== undefined && { comment: input.comment }),
})

/**
 * Time logged on the tasks of a project. Reading: any project role. Logging: project
 * member or admin, always as themselves. Changing an entry: its author or a project admin.
 */
export const timeService = {
  /** Entries of a task and of everything below it, with their total. */
  getTaskTime: async (projectId: string, number: number, signal?: AbortSignal): Promise<TaskTime> => {
    const dto = await domainApiClient.get<{ entries: TimeEntryDto[]; total_minutes: number }>(
      `/projects/${projectId}/tasks/${number}/time`,
      { signal },
    )
    return { entries: dto.entries.map(toEntry), totalMinutes: dto.total_minutes }
  },

  logTime: async (projectId: string, number: number, input: TimeEntryInput) =>
    toEntry(
      await domainApiClient.post<TimeEntryDto>(
        `/projects/${projectId}/tasks/${number}/time`,
        toBody(input),
      ),
    ),

  updateEntry: async (projectId: string, entryId: string, input: Partial<TimeEntryInput>) =>
    toEntry(
      await domainApiClient.patch<TimeEntryDto>(`/projects/${projectId}/time/${entryId}`, toBody(input)),
    ),

  deleteEntry: (projectId: string, entryId: string) =>
    domainApiClient.delete<void>(`/projects/${projectId}/time/${entryId}`),

  getReport: async (projectId: string, range: TimeRange, signal?: AbortSignal): Promise<TimeReport> => {
    const dto = await domainApiClient.get<TimeReportDto>(`/projects/${projectId}/time/report`, {
      params: { from: range.from, to: range.to },
      signal,
    })
    return {
      totalMinutes: dto.total_minutes,
      entryCount: dto.entry_count,
      estimateMinutes: dto.estimate_minutes,
      loggedOnEstimatedMinutes: dto.logged_on_estimated_minutes,
      byEpic: dto.by_epic.map((row) => ({
        epic: row.epic && toTask(row.epic),
        estimateMinutes: row.estimate_minutes,
        loggedMinutes: row.logged_minutes,
      })),
      byUser: dto.by_user.map((row) => ({ user: toUser(row.user), minutes: row.minutes })),
      byWeek: dto.by_week.map((row) => ({ weekStart: row.week_start, minutes: row.minutes })),
      byUserWeek: dto.by_user_week.map((row) => ({
        user: toUser(row.user),
        weekStart: row.week_start,
        minutes: row.minutes,
      })),
    }
  },
}
