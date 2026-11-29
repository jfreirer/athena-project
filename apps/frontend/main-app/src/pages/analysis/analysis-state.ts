import { tabSearch, type TabSearch } from "@/hooks/use-url-tab"
import { validateTimeRangeSearch, type TimeRangeSearch } from "@/lib/time-range"

export const ANALYSIS_TABS = ["hours", "flow", "estimates", "backlog"] as const
export type AnalysisTab = (typeof ANALYSIS_TABS)[number]

/** Search params of the analysis page: the project, the period, and the tab shown. */
export type AnalysisSearch = TimeRangeSearch & TabSearch & { project?: string }

export function validateAnalysisSearch(search: Record<string, unknown>): AnalysisSearch {
  return {
    ...validateTimeRangeSearch(search),
    ...tabSearch(ANALYSIS_TABS)(search),
    project: typeof search.project === "string" ? search.project : undefined,
  }
}
