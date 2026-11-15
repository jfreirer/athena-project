import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import { toPage, toPageParams, type PageDto, type PageRequest } from '@/lib/http/pagination'
import type {
  ActivityFilter,
  ActivityItem,
  ActivityItemDto,
  Comment,
  CommentDto,
  TaskEvent,
  TaskEventDto,
  UserRefDto,
} from './comments.types'

const toUser = (dto: UserRefDto) => ({ id: dto.user_id, email: dto.email, fullName: dto.full_name })

export const toComment = (dto: CommentDto): Comment => ({
  id: dto.comment_id,
  taskId: dto.task_id,
  author: toUser(dto.author),
  body: dto.body,
  createdAt: dto.created_at,
  editedAt: dto.edited_at,
})

export const toTaskEvent = (dto: TaskEventDto): TaskEvent => ({
  id: dto.event_id,
  kind: dto.kind,
  data: dto.data,
  actor: toUser(dto.actor),
  createdAt: dto.created_at,
})

const toActivityItem = (dto: ActivityItemDto): ActivityItem =>
  dto.type === 'comment'
    ? { type: 'comment', id: dto.comment.comment_id, createdAt: dto.created_at, comment: toComment(dto.comment) }
    : { type: 'event', id: dto.event.event_id, createdAt: dto.created_at, event: toTaskEvent(dto.event) }

/**
 * Comments on a project and its work items, and the activity (comments + history) of a
 * work item. Reading: any project role. Commenting: project member or admin. Editing:
 * the author. Deleting: the author or a project admin.
 */
export const commentsService = {
  /** Comments and history of a work item, newest first. */
  getTaskActivity: async (
    projectId: string,
    number: number,
    { only, ...page }: PageRequest & { only: ActivityFilter },
    signal?: AbortSignal,
  ) =>
    toPage(
      await domainApiClient.get<PageDto<ActivityItemDto>>(
        `/projects/${projectId}/tasks/${number}/activity`,
        { params: { ...toPageParams(page), only }, signal },
      ),
      toActivityItem,
    ),

  /** Comments on the project itself, newest first. */
  getProjectComments: async (projectId: string, page: PageRequest, signal?: AbortSignal) =>
    toPage(
      await domainApiClient.get<PageDto<CommentDto>>(`/projects/${projectId}/comments`, {
        params: toPageParams(page),
        signal,
      }),
      toComment,
    ),

  /** On the project, or on its work item `number`. */
  addComment: async (projectId: string, body: string, number?: number) =>
    toComment(
      await domainApiClient.post<CommentDto>(
        number === undefined
          ? `/projects/${projectId}/comments`
          : `/projects/${projectId}/tasks/${number}/comments`,
        { body },
      ),
    ),

  updateComment: async (projectId: string, commentId: string, body: string) =>
    toComment(
      await domainApiClient.patch<CommentDto>(`/projects/${projectId}/comments/${commentId}`, {
        body,
      }),
    ),

  deleteComment: (projectId: string, commentId: string) =>
    domainApiClient.delete<void>(`/projects/${projectId}/comments/${commentId}`),
}
