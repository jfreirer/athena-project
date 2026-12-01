import { useEffect, useState } from "react"

import { cn } from "@/lib/utils"

const NAME = "Athena"
const DESCRIPTOR = "Manager"
/** Time between two letters. */
const LETTER_MS = 140

/** With "reduce motion" on, the name is shown at once and the cursor stays still. */
const prefersReducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches

/**
 * The app name, typed out letter by letter each time it mounts (each visit to the login page).
 * It ends with the violet dot, the descriptor and a blinking cursor.
 */
export function TypedWordmark() {
  const [typed, setTyped] = useState(() => (prefersReducedMotion() ? NAME.length : 0))
  const done = typed === NAME.length

  useEffect(() => {
    if (done) return
    const timeout = setTimeout(() => setTyped((count) => count + 1), LETTER_MS)
    return () => clearTimeout(timeout)
  }, [typed, done])

  return (
    <div className="flex items-start gap-3">
      <h1 className="text-6xl leading-none font-semibold tracking-[-0.035em]">
        <span className="sr-only">
          {NAME}. {DESCRIPTOR}
        </span>
        <span aria-hidden>
          {NAME.slice(0, typed)}
          {done && <span className="text-primary">.</span>}
          <span
            className={cn(
              "ml-1 inline-block h-[0.8em] w-[3px] translate-y-[0.06em] rounded-full bg-primary",
              done && "motion-safe:animate-[caret-blink_1s_step-end_infinite]",
            )}
          />
        </span>
      </h1>
      {done && (
        <span className="pt-2 text-xs leading-none font-medium tracking-[0.18em] text-muted-foreground uppercase motion-safe:animate-in motion-safe:fade-in">
          {DESCRIPTOR}
        </span>
      )}
    </div>
  )
}
