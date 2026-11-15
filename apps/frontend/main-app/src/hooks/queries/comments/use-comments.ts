import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import { homeKeys } from '@/hooks/queries/home/home.keys'
import { projectsKeys } from '@/hooks/queries/projects/projects.keys'
import { tasksKeys } from '@/hooks/queries/tasks/tasks.keys'
import { useActiveOrganizationId } from '@/hooks/use-active-organization-id'
import { commentsService } from '@/services/comments/comments.service'
import type { ActivityFilter } from '@/services/comments/comments.types'

/** Items per page of a timeline ("Ver anteriores" loads the next one). */
const PAGE_SIZE = 20

/**
 * Under the task keys: any change of a task (which writes its history) refreshes its
 * activity, and commenting refreshes the comment counters of the task lists.
 */
const activityKey = (
  organizationId: string | null,
  projectId: string,
  number: number,
  only: ActivityFilter,
) => [...tasksKeys.all(organizationId, projectId), 'activity', number, only] as const

const projectCommentsKey = (organizationId: string | null, projectId: string) =>
  [...projectsKeys.detail(organizationId, projectId), 'comments'] as const

/** Activity of a work item, newest first, one page at a time. */
export function useTaskActivity(projectId: string, number: number, only: ActivityFilter) {
  const organizationId = useActiveOrganizationId()
  return useInfiniteQuery({
    queryKey: activityKey(organizationId, projectId, number, only),
    queryFn: ({ pageParam, signal }) =>
      commentsService.getTaskActivity(
        projectId,
        number,
        { page: pageParam, pageSize: PAGE_SIZE, only },
        signal,
      ),
    initialPageParam: 1,
    getNextPageParam: (last) => (last.page < last.pages ? last.page + 1 : undefined),
    enabled: !!organizationId,
  })
}

/** Comments on the project itself, newest first, one page at a time. */
export function useProjectComments(projectId: string) {
  const organizationId = useActiveOrganizationId()
  return useInfiniteQuery({
    queryKey: projectCommentsKey(organizationId, projectId),
    queryFn: ({ pageParam, signal }) =>
      commentsService.getProjectComments(projectId, { page: pageParam, pageSize: PAGE_SIZE }, signal),
    initialPageParam: 1,
    getNextPageParam: (last) => (last.page < last.pages ? last.page + 1 : undefined),
    enabled: !!organizationId,
  })
}

/** Comments of a work item (`number`) or of the project (no `number`). */
function useInvalidateComments(projectId: string, number?: number) {
  const queryClient = useQueryClient()
  const organizationId = useActiveOrganizationId()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({
        queryKey:
          number === undefined
            ? projectCommentsKey(organizationId, projectId)
            : tasksKeys.all(organizationId, projectId),
      }),
      // The recent activity on the home page
      queryClient.invalidateQueries({ queryKey: homeKeys.all }),
    ])
}

const ERRORS = {
  403: 'No tienes permiso para hacer esto con el comentario.',
  404: 'El comentario ya no existe. Recarga la página.',
}

/** Errors are shown by the composer. */
export function useAddComment(projectId: string, number?: number) {
  const invalidate = useInvalidateComments(projectId, number)
  return useMutation({
    mutationFn: (body: string) => commentsService.addComment(projectId, body, number),
    meta: { inlineErrors: true },
    onSuccess: invalidate,
  })
}

export function useUpdateComment(projectId: string, number?: number) {
  const invalidate = useInvalidateComments(projectId, number)
  return useMutation({
    mutationFn: ({ commentId, body }: { commentId: string; body: string }) =>
      commentsService.updateComment(projectId, commentId, body),
    meta: { errorMessages: ERRORS },
    onSuccess: invalidate,
  })
}

export function useDeleteComment(projectId: string, number?: number) {
  const invalidate = useInvalidateComments(projectId, number)
  return useMutation({
    mutationFn: (commentId: string) => commentsService.deleteComment(projectId, commentId),
    meta: { errorMessages: ERRORS },
    onSuccess: invalidate,
  })
}
