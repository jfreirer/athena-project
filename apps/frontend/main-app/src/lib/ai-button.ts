import { cn } from "@/lib/utils"

/**
 * Yellow look of the buttons that ask the assistant for something (propose a plan, suggest
 * an estimate or a bug resolution). Only while they can be used: disabled, they fall back to
 * their plain look.
 */
export const aiButtonClassName = (enabled: boolean, className?: string) =>
  cn(
    enabled &&
      "border-transparent bg-amber-400 text-amber-950 hover:bg-amber-400/90 aria-expanded:bg-amber-400 aria-expanded:text-amber-950 dark:bg-amber-400 dark:hover:bg-amber-400/90",
    className,
  )
