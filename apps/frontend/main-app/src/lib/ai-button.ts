import { cn } from "@/lib/utils"

/**
 * Yellow look of the buttons that ask the assistant for something (propose a plan, suggest
 * an estimate or a bug resolution). Only while they can be used: disabled, they fall back to
 * their plain look.
 */
export const aiButtonClassName = (enabled: boolean, className?: string) =>
  cn(
    enabled &&
      // `outline` sets its own dark background and hover text, so both need overriding here
      "border-transparent bg-ai text-ai-foreground hover:bg-ai/90 hover:text-ai-foreground aria-expanded:bg-ai aria-expanded:text-ai-foreground dark:bg-ai dark:hover:bg-ai/90",
    className,
  )
