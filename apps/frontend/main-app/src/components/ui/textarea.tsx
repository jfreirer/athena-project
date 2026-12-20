import * as React from "react"
import { cn } from "@/lib/utils"

/** `underline` (default): only the bottom line, as the inputs of forms. `pill`: the rounded box. */
const textareaVariants = {
  underline:
    "min-h-20 rounded-none border-0 border-b border-muted-foreground/40 bg-transparent px-0 py-2 disabled:border-dotted disabled:bg-transparent disabled:text-muted-foreground disabled:opacity-60 focus-visible:border-ring focus-visible:shadow-[0_1px_0_0_var(--color-ring)] aria-invalid:border-destructive aria-invalid:shadow-[0_1px_0_0_var(--color-destructive)]",
  pill: "rounded-2xl border border-input bg-input/20 px-3 py-2 focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30 aria-invalid:border-destructive aria-invalid:ring-2 aria-invalid:ring-destructive/20 dark:bg-input/30 dark:aria-invalid:border-destructive/50 dark:aria-invalid:ring-destructive/40",
}

function Textarea({
  className,
  variant = "underline",
  ...props
}: React.ComponentProps<"textarea"> & { variant?: keyof typeof textareaVariants }) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(
        "flex field-sizing-content min-h-16 w-full resize-none text-sm transition-colors outline-none placeholder:text-muted-foreground disabled:cursor-not-allowed disabled:opacity-50 md:text-xs/relaxed",
        textareaVariants[variant],
        className
      )}
      {...props}
    />
  )
}

export { Textarea }
