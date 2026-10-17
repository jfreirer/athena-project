const dateFormatter = new Intl.DateTimeFormat('es-ES', { dateStyle: 'medium' })

/** `12 oct 2026`. Empty string for null/invalid dates. */
export function formatDate(value: string | null | undefined) {
  if (!value) return ''
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? '' : dateFormatter.format(date)
}

const numberFormatter = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 })
const percentFormatter = new Intl.NumberFormat('es-ES', { style: 'percent', maximumFractionDigits: 1 })

/** `1.234` / `1,5`. */
export const formatNumber = (value: number) => numberFormatter.format(value)

/** `part` as a percentage of `total` (`0 %` when `total` is 0). */
export const formatShare = (part: number, total: number) =>
  percentFormatter.format(total ? part / total : 0)

/** `1 equipo` / `3 equipos`. */
export const plural = (count: number, one: string, many: string) =>
  `${formatNumber(count)} ${count === 1 ? one : many}`

/**
 * `31 dic 2026` for a date without time (`YYYY-MM-DD`, e.g. a due date). Parsed as a
 * local date: `new Date('2026-12-31')` would be UTC midnight and could show the day before.
 */
export function formatDay(value: string | null | undefined) {
  const match = value?.match(/^(\d{4})-(\d{2})-(\d{2})$/)
  if (!match) return ''
  const [, year, month, day] = match
  return dateFormatter.format(new Date(Number(year), Number(month) - 1, Number(day)))
}

/** Today in the user's time zone, as `YYYY-MM-DD`. */
export function localToday() {
  const today = new Date()
  return [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, '0'),
    String(today.getDate()).padStart(2, '0'),
  ].join('-')
}

const relativeFormatter = new Intl.RelativeTimeFormat('es-ES', { numeric: 'auto' })
const dateTimeFormatter = new Intl.DateTimeFormat('es-ES', { dateStyle: 'long', timeStyle: 'short' })

/** "hace 5 minutos", "ayer", "hace 3 días"... and the date after a month. */
export function formatRelative(value: string) {
  const date = new Date(value)
  const seconds = (date.getTime() - Date.now()) / 1000
  const units: [Intl.RelativeTimeFormatUnit, number][] = [
    ['minute', 60],
    ['hour', 3600],
    ['day', 86400],
  ]
  if (Math.abs(seconds) < 45) return 'ahora mismo'
  if (Math.abs(seconds) >= 30 * 86400) return formatDate(value)
  const [unit, size] = [...units].reverse().find(([, size]) => Math.abs(seconds) >= size) ?? units[0]
  return relativeFormatter.format(Math.round(seconds / size), unit)
}

/** "15 de octubre de 2026, 10:30" (e.g. the tooltip of a relative time). */
export const formatDateTime = (value: string) => dateTimeFormatter.format(new Date(value))
