import type { Icon } from "@phosphor-icons/react"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardAction,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { formatNumber } from "@/lib/format"
import { cn } from "@/lib/utils"

export interface Kpi {
  label: string
  value: number
  /** Shown instead of the formatted `value` (e.g. a duration, "12h 30m"). */
  display?: string
  badge: { text: string; icon?: Icon }
  headline: { text: string; icon: Icon; tone?: "warning" }
  detail: string
}

/** Columns on wide screens. Literal classes so Tailwind can see them. */
const COLUMNS = {
  2: "@5xl/main:grid-cols-2",
  3: "@5xl/main:grid-cols-3",
  4: "@5xl/main:grid-cols-4",
} as const

/**
 * KPI cards in the style of shadcn's dashboard-01 (`SectionCards`): gradient from the
 * primary tint (the theme colour), soft shadow, big number, trend badge and a two-line footer.
 *
 * The columns follow the width of the closest `@container/main`, not the viewport.
 */
export function KpiCards({
  kpis,
  columns = 4,
}: {
  /** `undefined` while loading: renders skeletons. */
  kpis: Kpi[] | undefined
  columns?: keyof typeof COLUMNS
}) {
  return (
    <div
      className={cn(
        "grid grid-cols-1 gap-4 @xl/main:grid-cols-2 *:data-[slot=card]:bg-linear-to-t *:data-[slot=card]:from-primary/5 *:data-[slot=card]:to-card *:data-[slot=card]:shadow-xs dark:*:data-[slot=card]:from-primary/45",
        COLUMNS[columns],
      )}
    >
      {kpis
        ? kpis.map((kpi) => <KpiCard key={kpi.label} {...kpi} />)
        : Array.from({ length: columns }, (_, index) => <KpiCardSkeleton key={index} />)}
    </div>
  )
}

function KpiCard({ label, value, display, badge, headline, detail }: Kpi) {
  const BadgeIcon = badge.icon
  const HeadlineIcon = headline.icon
  return (
    <Card className="@container/card">
      <CardHeader>
        <CardDescription>{label}</CardDescription>
        <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
          {display ?? formatNumber(value)}
        </CardTitle>
        <CardAction>
          <Badge variant="outline">
            {BadgeIcon && <BadgeIcon />}
            {badge.text}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter className="flex-col items-start gap-1.5 text-sm">
        <div
          className={cn(
            "line-clamp-1 flex items-center gap-2 font-medium",
            headline.tone === "warning" && "text-destructive",
          )}
        >
          {headline.text}
          <HeadlineIcon className="size-4" />
        </div>
        <div className="line-clamp-1 text-muted-foreground">{detail}</div>
      </CardFooter>
    </Card>
  )
}

function KpiCardSkeleton() {
  return (
    <Card>
      <CardHeader>
        <Skeleton className="h-4 w-24" />
        <Skeleton className="h-8 w-16" />
        <CardAction>
          <Skeleton className="h-5 w-20 rounded-4xl" />
        </CardAction>
      </CardHeader>
      <CardFooter className="flex-col items-start gap-1.5">
        <Skeleton className="h-4 w-40" />
        <Skeleton className="h-4 w-32" />
      </CardFooter>
    </Card>
  )
}
