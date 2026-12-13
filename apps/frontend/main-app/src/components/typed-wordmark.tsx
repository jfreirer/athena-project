import { useEffect, useState } from "react"

import { cn } from "@/lib/utils"

const NAME = "Athena"
const DESCRIPTOR = "Manager"
/** Time between two letters of the name. */
const LETTER_MS = 140
/** Time between two letters of the subtitle. */
const SUBTITLE_LETTER_MS = 15
/** Pause between the end of the name and the start of the subtitle. */
const SUBTITLE_START_MS = 450

/** With "reduce motion" on, everything is shown at once and the cursor stays still. */
const prefersReducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches

interface TypedWordmarkProps {
  subtitle: string
}

/**
 * The app name, typed out letter by letter each time it mounts (each visit to the login page),
 * followed by the subtitle, typed out the same way once the name is done.
 * The name ends with the violet dot and the descriptor; the cursor stays after the name and
 * blinks once it is done.
 */
export function TypedWordmark({ subtitle }: TypedWordmarkProps) {
  const [typed, setTyped] = useState(() => (prefersReducedMotion() ? NAME.length : 0))
  const [subtitleTyped, setSubtitleTyped] = useState(() =>
    prefersReducedMotion() ? subtitle.length : 0,
  )
  const nameDone = typed === NAME.length
  const subtitleDone = subtitleTyped === subtitle.length

  useEffect(() => {
    if (nameDone) return
    const timeout = setTimeout(() => setTyped((count) => count + 1), LETTER_MS)
    return () => clearTimeout(timeout)
  }, [typed, nameDone])

  useEffect(() => {
    if (!nameDone || subtitleDone) return
    const delay = subtitleTyped === 0 ? SUBTITLE_START_MS : SUBTITLE_LETTER_MS
    const timeout = setTimeout(() => setSubtitleTyped((count) => count + 1), delay)
    return () => clearTimeout(timeout)
  }, [nameDone, subtitleDone, subtitleTyped])

  return (
    <div>
      <div className="flex items-start gap-4">
        <h1 className="text-7xl leading-none md:text-8xl font-semibold tracking-[-0.035em]">
          <span className="sr-only">
            {NAME}. {DESCRIPTOR}
          </span>
          <span aria-hidden>
            {NAME.slice(0, typed)}
            {nameDone && <span className="text-primary">.</span>}
            <span
              className={cn(
                "ml-1 inline-block h-[0.8em] w-[3px] translate-y-[0.06em] rounded-full bg-primary",
                nameDone && "motion-safe:animate-[caret-blink_1s_step-end_infinite]",
              )}
            />
          </span>
        </h1>
        {nameDone && (
          <span className="pt-3 text-sm leading-none md:pt-4 md:text-base font-medium tracking-[0.18em] text-muted-foreground uppercase motion-safe:animate-in motion-safe:fade-in">
            {DESCRIPTOR}
          </span>
        )}
      </div>
      <p className="mt-4 text-2xl text-muted-foreground md:text-3xl">
        <span className="sr-only">{subtitle}</span>
        {/* The full text is rendered invisible so the typed text does not move the layout. */}
        <span aria-hidden className="grid">
          <span className="invisible col-start-1 row-start-1">{subtitle}</span>
          <span className="col-start-1 row-start-1">
            {subtitle.slice(0, subtitleTyped)}
          </span>
        </span>
      </p>
    </div>
  )
}
