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
