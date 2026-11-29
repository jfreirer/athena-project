import { ragApiClient } from '@/lib/http/clients/rag-api.client'
import { getErrorMessage } from '@/lib/http/error-message'
import type {
  ProjectEstimateReview,
  ProjectEstimateReviewDto,
  TaskEstimateReview,
  TaskEstimateReviewDto,
} from './estimate-review.types'

function toTaskReview(dto: TaskEstimateReviewDto): TaskEstimateReview {
  return {
    reviewable: dto.reviewable,
    reason: dto.reason,
    estimateMinutes: dto.estimate_minutes,
    actualMinutes: dto.actual_minutes,
    range: dto.range,
    flagged: dto.flagged,
    direction: dto.direction,
  }
}

export const estimateReviewService = {
  /** Whether a finished task's estimate is outside the range of its similar finished tasks. */
  async task(projectId: string, taskId: string): Promise<TaskEstimateReview> {
    const dto = await ragApiClient.get<TaskEstimateReviewDto>(
      `/projects/${projectId}/tasks/${taskId}/estimate-review`,
      { signal: AbortSignal.timeout(10_000) },
    )
    return toTaskReview(dto)
  },

  /** The finished tasks of a project whose estimate is outside the range, the farthest first. */
  async project(projectId: string): Promise<ProjectEstimateReview> {
    const dto = await ragApiClient.get<ProjectEstimateReviewDto>(
      `/projects/${projectId}/estimate-review`,
      { signal: AbortSignal.timeout(60_000) },
    )
    return {
      checked: dto.checked,
      flagged: dto.flagged.map((task) => ({
        taskId: task.task_id,
        key: task.key,
        number: Number(task.key.split('-').pop()),
        title: task.title,
        projectId: task.project_id,
        projectName: task.project_name,
        estimateMinutes: task.estimate_minutes,
        actualMinutes: task.actual_minutes,
        range: task.range,
        direction: task.direction,
      })),
    }
  },
}

export function getEstimateReviewErrorMessage(error: unknown) {
  return getErrorMessage(error, {
    503: 'La revisión de estimaciones no está disponible ahora mismo. Inténtalo más tarde.',
  })
}
