import type { IndexSourceType } from "@/services/indexing/indexing.types"

/** One colour per type, from the theme's purples plus a gold accent. White labels read on all. */
export const SOURCE_TYPE_COLORS: Record<IndexSourceType, string> = {
  project: "var(--chart-5)",
  task: "var(--chart-4)",
  task_history: "var(--chart-3)",
  comment: "var(--chart-2)",
  document: "oklch(0.62 0.12 85)",
}
