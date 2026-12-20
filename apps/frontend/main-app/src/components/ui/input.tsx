import * as React from "react"
import { Input as InputPrimitive } from "@base-ui/react/input"
import { cn } from "@/lib/utils"

/**
 * `underline` (default): only the bottom line, for the fields of forms; it turns thicker and
 * accent-coloured on focus, red when invalid. `pill`: the rounded box of the search bars and
 * filters.
 */
const inputVariants = {
  underline:
    "h-8 rounded-none border-0 border-b border-muted-foreground/40 bg-transparent px-0 py-0.5 disabled:border-dotted disabled:bg-transparent disabled:text-muted-foreground disabled:opacity-60 focus-visible:border-ring focus-visible:shadow-[0_1px_0_0_var(--color-ring)] aria-invalid:border-destructive aria-invalid:shadow-[0_1px_0_0_var(--color-destructive)]",
  pill: "h-7 rounded-full border border-input bg-input/20 px-3 py-0.5 focus-visible:border-ring focus-visible:ring-2 focus-visible:ring-ring/30 aria-invalid:border-destructive aria-invalid:ring-2 aria-invalid:ring-destructive/20 dark:bg-input/30 dark:aria-invalid:border-destructive/50 dark:aria-invalid:ring-destructive/40",
}

function Input({
  className,
  type,
  variant = "underline",
  ...props
}: React.ComponentProps<"input"> & { variant?: keyof typeof inputVariants }) {
  return (
    <InputPrimitive
      type={type}
      data-slot="input"
      className={cn(
        "w-full min-w-0 text-sm transition-colors outline-none file:inline-flex file:h-6 file:border-0 file:bg-transparent file:text-xs/relaxed file:font-medium file:text-foreground placeholder:text-muted-foreground disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 md:text-xs/relaxed",
        inputVariants[variant],
        className
      )}
      {...props}
    />
  )
}

export { Input }
