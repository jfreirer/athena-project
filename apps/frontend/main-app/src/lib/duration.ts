/**
 * Durations in minutes, as people write them: "1h 30m", "1h30", "1.5h", "1,5 h", "90m",
 * "1:30" or a bare number of hours ("2"). Null when it is not a duration (or is 0).
 */
export function parseDuration(text: string): number | null {
  const value = text.trim().toLowerCase().replace(',', '.')
  if (!value) return null

  let minutes: number | null = null
  const clock = value.match(/^(\d+):([0-5]\d)$/)
  const units = value.match(/^(?:(\d+(?:\.\d+)?)\s*h)?\s*(?:(\d+)\s*m?)?$/)
  if (clock) {
    minutes = Number(clock[1]) * 60 + Number(clock[2])
  } else if (/^\d+(?:\.\d+)?$/.test(value)) {
    // A bare number is hours
    minutes = Number(value) * 60
  } else if (/^\d+\s*m$/.test(value)) {
    minutes = Number(value.replace('m', ''))
  } else if (units && (units[1] || units[2])) {
    minutes = Number(units[1] ?? 0) * 60 + Number(units[2] ?? 0)
  }
  if (minutes === null || !Number.isFinite(minutes)) return null
  minutes = Math.round(minutes)
  return minutes > 0 ? minutes : null
}

/** "1h 30m", "45m", "8h" ("0h" for 0). */
export function formatDuration(minutes: number) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours && rest) return `${hours}h ${rest}m`
  if (rest) return `${rest}m`
  return `${hours}h`
}

/** Hours with one decimal, e.g. for charts ("12,5"). */
export const toHours = (minutes: number) => Math.round((minutes / 60) * 10) / 10
