/** `FlowWeekRead` in the domain API. */
export interface FlowWeekDto {
  week_start: string
  created: number
  completed: number
}

/** `AnalysisRead` in the domain API. */
export interface AnalysisDto {
  date_from: string | null
  date_to: string | null
  flow: { by_week: FlowWeekDto[]; created_total: number; completed_total: number }
  estimates: {
    points: { key: string; title: string; estimate_minutes: number; actual_minutes: number }[]
  }
  backlog: {
    by_status: { status: string; name: string; count: number }[]
    total: number
    overdue: number
    without_estimate: number
    without_description: number
  }
}

export interface Analysis {
  flow: {
    byWeek: { weekStart: string; created: number; completed: number }[]
    createdTotal: number
    completedTotal: number
  }
  estimates: {
    points: { key: string; title: string; estimateMinutes: number; actualMinutes: number }[]
  }
  backlog: {
    byStatus: { status: string; name: string; count: number }[]
    total: number
    overdue: number
    withoutEstimate: number
    withoutDescription: number
  }
}
