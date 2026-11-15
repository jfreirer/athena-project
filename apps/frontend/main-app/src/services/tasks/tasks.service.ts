import { ApiError } from '@/lib/http/api-error'
import { getErrorMessage } from '@/lib/http/error-message'
import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toPage, toPageParams, type PageDto } from '@/lib/http/pagination'
import type {
  BugDetails,
  Task,
  TaskCreateInput,
  TaskDto,
  TaskFilters,
  TasksRequest,
  TaskUpdateInput,
} from './tasks.types'

export function toTask(dto: TaskDto): Task {
  return {
    id: dto.task_id,
    number: dto.number,
    identifier: dto.identifier,
    type: dto.type,
    title: dto.title,
    description: dto.description,
    status: { id: dto.status.status_id, name: dto.status.name, category: dto.status.category },
    priority: dto.priority,
    dueDate: dto.due_date,
    parent: dto.parent && {
      id: dto.parent.task_id,
      number: dto.parent.number,
      identifier: dto.parent.identifier,
      type: dto.parent.type,
      title: dto.parent.title,
      status: {
        id: dto.parent.status.status_id,
        name: dto.parent.status.name,
        category: dto.parent.status.category,
      },
    },
    assignee: dto.assignee && {
      id: dto.assignee.user_id,
      email: dto.assignee.email,
      fullName: dto.assignee.full_name,
    },
    bug: dto.bug && {
      severity: dto.bug.severity,
      stepsToReproduce: dto.bug.steps_to_reproduce,
      environment: dto.bug.environment,
      affectedVersion: dto.bug.affected_version,
      resolution: dto.bug.resolution,
      rootCause: dto.bug.root_cause,
      resolutionSummary: dto.bug.resolution_summary,
      fixedInVersion: dto.bug.fixed_in_version,
    },
    childCount: dto.child_count,
    doneChildCount: dto.done_child_count,
    estimateMinutes: dto.estimate_minutes,
    totalEstimateMinutes: dto.total_estimate_minutes,
    loggedMinutes: dto.logged_minutes,
    commentCount: dto.comment_count,
    createdBy: dto.created_by,
    createdAt: dto.created_at,
    updatedAt: dto.updated_at,
  }
}

function toFilterParams(filters: TaskFilters) {
  return {
    type: filters.types,
    status_id: filters.statusIds,
    status_category: filters.statusCategories,
    severity: filters.severities,
    assignee_id: filters.assigneeId,
    unassigned: filters.unassigned || undefined,
    parent: filters.parentNumber,
    without_parent: filters.withoutParent || undefined,
    search: filters.search || undefined,
  }
}

/** Only the fields present in `input` are sent (`null` clears them). */
function toTaskBody(input: TaskUpdateInput & { type?: TaskCreateInput['type'] }) {
  const body: Record<string, unknown> = {}
  if (input.type !== undefined) body.type = input.type
  if (input.title !== undefined) body.title = input.title
  if (input.description !== undefined) body.description = input.description
  if (input.statusId !== undefined) body.status_id = input.statusId
  if (input.priority !== undefined) body.priority = input.priority
  if (input.dueDate !== undefined) body.due_date = input.dueDate
  if (input.parentNumber !== undefined) body.parent_number = input.parentNumber
  if (input.assigneeId !== undefined) body.assignee_id = input.assigneeId
  if (input.estimateMinutes !== undefined) body.estimate_minutes = input.estimateMinutes
  if (input.bug !== undefined) body.bug = toBugBody(input.bug)
  return body
}

function toBugBody(bug: Partial<BugDetails>) {
  const body: Record<string, unknown> = {}
  if (bug.severity !== undefined) body.severity = bug.severity
  if (bug.stepsToReproduce !== undefined) body.steps_to_reproduce = bug.stepsToReproduce
  if (bug.environment !== undefined) body.environment = bug.environment
  if (bug.affectedVersion !== undefined) body.affected_version = bug.affectedVersion
  if (bug.resolution !== undefined) body.resolution = bug.resolution
  if (bug.rootCause !== undefined) body.root_cause = bug.rootCause
  if (bug.resolutionSummary !== undefined) body.resolution_summary = bug.resolutionSummary
  if (bug.fixedInVersion !== undefined) body.fixed_in_version = bug.fixedInVersion
  return body
}

const tasksPath = (projectId: string) => `/projects/${projectId}/tasks`

/**
 * Epics, tasks, bugs and subtasks of a project, addressed by their number (ATH-12 -> 12).
 * Reading: any project role. Creating/editing: project member or admin. Deleting:
 * project admin. Organization admins can do everything.
 */
export const tasksService = {
  /** One page of tasks (by number unless `sort` says otherwise). */
  getTasks: async (
    projectId: string,
    { page, pageSize, sort, order, ...filters }: TasksRequest,
    signal?: AbortSignal,
  ) =>
    toPage(
      await domainApiClient.get<PageDto<TaskDto>>(tasksPath(projectId), {
        params: { ...toPageParams({ page, pageSize }), ...toFilterParams(filters), sort, order },
        signal,
      }),
      toTask,
    ),

  getTask: async (projectId: string, number: number, signal?: AbortSignal) =>
    toTask(await domainApiClient.get<TaskDto>(`${tasksPath(projectId)}/${number}`, { signal })),

  /** Takes the next number of the project. */
  createTask: async (projectId: string, input: TaskCreateInput) =>
    toTask(await domainApiClient.post<TaskDto>(tasksPath(projectId), toTaskBody(input))),

  updateTask: async (projectId: string, number: number, input: TaskUpdateInput) =>
    toTask(
      await domainApiClient.patch<TaskDto>(`${tasksPath(projectId)}/${number}`, toTaskBody(input)),
    ),

  /** Also deletes its subtasks. Deleting an epic keeps its tasks (outside any epic). */
  deleteTask: (projectId: string, number: number) =>
    domainApiClient.delete<void>(`${tasksPath(projectId)}/${number}`),
}

/** Spanish versions of the 422 `detail` messages of the tasks API (hierarchy, assignee). */
const UNPROCESSABLE_MESSAGES: [RegExp, (match: RegExpMatchArray) => string][] = [
  [/^A subtask must belong to a task or a bug$/, () => 'Una subtarea debe pertenecer a una tarea o a un bug.'],
  [/^An epic cannot have a parent$/, () => 'Una épica no puede pertenecer a otra tarea.'],
  [/^The parent of a task must be an epic$/, () => 'Una tarea solo puede pertenecer a una épica.'],
  [/^The parent of a bug must be an epic$/, () => 'Un bug solo puede pertenecer a una épica.'],
  [
    /^The parent of a subtask must be a task or a bug$/,
    () => 'Una subtarea solo puede pertenecer a una tarea o a un bug.',
  ],
  [/^(\S+) does not exist in this project$/, (match) => `${match[1]} no existe en este proyecto.`],
  [/^The parent task or the status no longer exists$/, () => 'La tarea padre o el estado ya no existen.'],
  [/^The status does not exist in this project$/, () => 'Ese estado ya no existe en el proyecto.'],
  [/^Only bugs have bug details$/, () => 'Solo los bugs tienen datos de bug.'],
  [/^Only tasks and bugs have an estimate$/, () => 'Solo las tareas y los bugs tienen estimación.'],
  [
    /^The assignee must be a member of the project$/,
    () => 'El responsable debe participar en el proyecto.',
  ],
]

/** User-facing message of a failed task request (create, update or delete). */
export function getTaskErrorMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 409) {
    const detail = (error.body as { detail?: unknown } | undefined)?.detail
    const match = typeof detail === 'string' && detail.match(/from '(.+)' to '(.+)'$/)
    if (match) return `El flujo de trabajo no permite pasar de «${match[1]}» a «${match[2]}».`
  }
  if (error instanceof ApiError && error.status === 422) {
    const detail = (error.body as { detail?: unknown } | undefined)?.detail
    if (typeof detail === 'string') {
      for (const [pattern, message] of UNPROCESSABLE_MESSAGES) {
        const match = detail.match(pattern)
        if (match) return message(match)
      }
    }
    return 'Los datos introducidos no son válidos.'
  }
  return getErrorMessage(error, { 404: 'La tarea ya no existe. Recarga la página.' })
}
