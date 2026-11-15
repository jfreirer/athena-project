import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toPage, toPageParams, type PageDto, type PageRequest } from '@/lib/http/pagination'
import { toComment, toTaskEvent } from '@/services/comments/comments.service'
import { toTask } from '@/services/tasks/tasks.service'
import type {
  HomeActivityDto,
  HomeActivityItem,
  HomeProject,
  HomeProjectDto,
  HomeSummary,
  HomeSummaryDto,
  HomeTask,
  HomeTaskDto,
  HomeTasksRequest,
  ProjectRef,
  ProjectRefDto,
  TaskRef,
  TaskRefDto,
} from './home.types'

const toProjectRef = (dto: ProjectRefDto): ProjectRef => ({
  id: dto.project_id,
  key: dto.key,
  name: dto.name,
})

const toTaskRef = (dto: TaskRefDto): TaskRef => ({
  id: dto.task_id,
  number: dto.number,
  identifier: dto.identifier,
  type: dto.type,
  title: dto.title,
})

const toSummary = (dto: HomeSummaryDto): HomeSummary => ({
  openTasks: dto.open_tasks,
  inProgressTasks: dto.in_progress_tasks,
  overdueTasks: dto.overdue_tasks,
  upcomingTasks: dto.upcoming_tasks,
  projects: dto.projects,
  loggedMinutesWeek: dto.logged_minutes_week,
  loggedMinutesPrevWeek: dto.logged_minutes_prev_week,
  weekStart: dto.week_start,
})

const toHomeTask = (dto: HomeTaskDto): HomeTask => ({
  ...toTask(dto),
  project: toProjectRef(dto.project),
  projectRole: dto.project_role,
})

const toHomeProject = (dto: HomeProjectDto): HomeProject => ({
  id: dto.project_id,
  key: dto.key,
  name: dto.name,
  description: dto.description,
  role: dto.role,
  memberCount: dto.member_count,
  totalTasks: dto.total_tasks,
  doneTasks: dto.done_tasks,
  myOpenTasks: dto.my_open_tasks,
})

function toHomeActivity(dto: HomeActivityDto): HomeActivityItem {
  const base = {
    createdAt: dto.created_at,
    project: toProjectRef(dto.project),
    task: dto.task && toTaskRef(dto.task),
  }
  return dto.comment
    ? { ...base, type: 'comment', id: dto.comment.comment_id, comment: toComment(dto.comment) }
    : { ...base, type: 'event', id: dto.event!.event_id, event: toTaskEvent(dto.event!) }
}

/**
 * The home page: the work, projects and activity of the current user in the active
 * organization (`X-Organization-Id`). Any member of the organization can read them.
 *
 * `today` is the day in the user's time zone (`YYYY-MM-DD`): the API does not know it, and
 * it decides what is overdue and which week it is.
 */
export const homeService = {
  getSummary: async (today: string, signal?: AbortSignal) =>
    toSummary(
      await domainApiClient.get<HomeSummaryDto>('/home/summary', { params: { today }, signal }),
    ),

  /** Tasks assigned to the user in any project, closest due date first. */
  getTasks: async (
    today: string,
    { page, pageSize, statusCategories, due }: HomeTasksRequest,
    signal?: AbortSignal,
  ) =>
    toPage(
      await domainApiClient.get<PageDto<HomeTaskDto>>('/home/tasks', {
        params: { ...toPageParams({ page, pageSize }), today, status_category: statusCategories, due },
        signal,
      }),
      toHomeTask,
    ),

  /** Projects the user is a member of, those with the most unfinished work first. */
  getProjects: async (page: PageRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<HomeProjectDto>>('/home/projects', {
        params: toPageParams(page),
        signal,
      }),
      toHomeProject,
    ),

  /** Comments and history of the projects the user can see, newest first. */
  getActivity: async (page: PageRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<HomeActivityDto>>('/home/activity', {
        params: toPageParams(page),
        signal,
      }),
      toHomeActivity,
    ),
}
