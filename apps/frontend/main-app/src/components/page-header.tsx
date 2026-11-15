import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

interface PageHeaderProps {
  title: ReactNode
  description?: ReactNode
  /** Buttons at the end of the title row. */
  actions?: ReactNode
  /** Anything that belongs under the description (links, badges). */
  children?: ReactNode
  /** Narrow the text column (long descriptions read better under ~42rem). */
  className?: string
}

/**
 * Title of a page: the same size, spacing and place of the actions everywhere, so moving
 * between pages doesn't shift the content.
 */
export function PageHeader({ title, description, actions, children, className }: PageHeaderProps) {
  return (
    <header className={cn("flex flex-wrap items-start justify-between gap-x-4 gap-y-2", className)}>
      <div className="flex min-w-0 flex-col gap-1">
        <h1 className="text-xl font-semibold tracking-tight break-words">{title}</h1>
        {description && <p className="max-w-2xl text-sm text-muted-foreground">{description}</p>}
        {children}
      </div>
      {actions && <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
    </header>
  )
}
