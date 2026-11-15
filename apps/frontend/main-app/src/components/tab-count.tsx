import type { ReactNode } from "react"

import { Badge } from "@/components/ui/badge"

/**
 * What a tab holds, next to its label: the number of its elements (or a total such as the
 * logged hours, passed as `children`). Every tab of the application uses it so they all look
 * and behave alike: nothing is shown while there is nothing to count or the count is loading.
 */
export function TabCount({ value, children }: { value: number | undefined; children?: ReactNode }) {
  if (!value) return null
  return (
    <Badge variant="secondary" className="ml-0.5 tabular-nums">
      {children ?? value}
    </Badge>
  )
}
