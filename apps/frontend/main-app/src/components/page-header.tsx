import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

/**
 * The mark of a page header: a thick vertical bar, in the theme colour (a lighter one in dark mode), on the left of its
 * title and description. It is as tall as the text it marks. Used by every page title.
 */
export const HEADER_MARK =
  "relative pl-4 before:absolute before:inset-y-0.5 before:left-0 before:w-1 before:rounded-full before:bg-primary dark:before:bg-ring"

interface PageHeaderProps {
  title: ReactNode
  description?: ReactNode
  /** Buttons at the end of the title row. */
  actions?: ReactNode
  /** Anything that belongs under the description (links, badges). */
  children?: ReactNode
  /** Narrow the text column (long descriptions read better under ~42rem). */
  className?: string
  /** Colour of the mark on the left (the theme's primary colour by default). */
  markClassName?: string
}

/**
 * Title of a page: the same size, spacing, mark and place of the actions everywhere, so moving
 * between pages doesn't shift the content.
 */
export function PageHeader({
  title,
  description,
  actions,
  children,
  className,
  markClassName,
}: PageHeaderProps) {
  return (
    <header className={cn("flex flex-wrap items-start justify-between gap-x-4 gap-y-2", className)}>
      <div className={cn("flex min-w-0 flex-col gap-1", HEADER_MARK, markClassName)}>
        <h1 className="text-xl font-semibold tracking-tight break-words">{title}</h1>
        {description && <p className="max-w-2xl text-sm text-muted-foreground">{description}</p>}
        {children}
      </div>
      {actions && <div className="flex h-7 shrink-0 items-center gap-2">{actions}</div>}
    </header>
  )
}
