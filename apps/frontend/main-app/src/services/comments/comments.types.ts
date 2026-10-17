import type { TaskUser } from '@/services/tasks/tasks.types'

export interface UserRefDto {
  user_id: string
  email: string
  full_name: string | null
}

/** `CommentRead` in the domain API. */
export interface CommentDto {
  comment_id: string
  task_id: string | null
  author: UserRefDto
  body: string
  created_at: string
  edited_at: string | null
}

export interface Comment {
  id: string
  /** Null: a comment on the project itself. */
  taskId: string | null
  author: TaskUser
  /** Plain text. */
  body: string
  createdAt: string
  /** Last edit of its text (null: never). */
  editedAt: string | null
}

export type TaskEventKind = 'created' | 'field_changed' | 'bug_changed'

/** Why a change happened when it was not a direct edit of the item. */
export type TaskEventReason = 'status_deleted' | 'epic_deleted' | 'member_left'

/**
 * Data of a history event (`TaskEventKind` in the API). Values are snapshots taken
 * when it happened (names, not ids).
 */
export interface TaskEventData {
  /** `created`: type and title of the new item. */
  type?: string
  title?: string
  /** `field_changed` / `bug_changed`. Long texts have no `from`/`to`. */
  field?: string
  from?: unknown
  to?: unknown
  reason?: TaskEventReason
}

export interface TaskEventDto {
  event_id: string
  kind: TaskEventKind
  data: TaskEventData
  actor: UserRefDto
  created_at: string
}

export interface TaskEvent {
  id: string
  kind: TaskEventKind
  data: TaskEventData
  actor: TaskUser
  createdAt: string
}

export type ActivityItemDto =
  | { type: 'comment'; created_at: string; comment: CommentDto; event: null }
  | { type: 'event'; created_at: string; comment: null; event: TaskEventDto }

export type ActivityItem =
  | { type: 'comment'; id: string; createdAt: string; comment: Comment }
  | { type: 'event'; id: string; createdAt: string; event: TaskEvent }

/** What the timeline of a work item shows. */
export type ActivityFilter = 'all' | 'comments' | 'history'
