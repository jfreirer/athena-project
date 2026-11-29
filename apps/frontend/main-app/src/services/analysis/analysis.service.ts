import { domainApiClient } from '@/lib/http/clients/domain-api.client'
import type { TimeRange } from '@/services/time/time.types'
import type { Analysis, AnalysisDto } from './analysis.types'

export const analysisService = {
  /** Flow, estimates and backlog of a project in a period (domain API). Read only. */
  async get(projectId: string, range: TimeRange, signal?: AbortSignal): Promise<Analysis> {
    const dto = await domainApiClient.get<AnalysisDto>(`/projects/${projectId}/analysis`, {
      params: { from: range.from, to: range.to },
      signal,
    })
    return {
      flow: {
        byWeek: dto.flow.by_week.map((week) => ({
          weekStart: week.week_start,
          created: week.created,
          completed: week.completed,
        })),
        createdTotal: dto.flow.created_total,
        completedTotal: dto.flow.completed_total,
      },
      estimates: {
        points: dto.estimates.points.map((point) => ({
          key: point.key,
          title: point.title,
          estimateMinutes: point.estimate_minutes,
          actualMinutes: point.actual_minutes,
        })),
      },
      backlog: {
        byStatus: dto.backlog.by_status,
        total: dto.backlog.total,
        overdue: dto.backlog.overdue,
        withoutEstimate: dto.backlog.without_estimate,
        withoutDescription: dto.backlog.without_description,
      },
    }
  },
}
