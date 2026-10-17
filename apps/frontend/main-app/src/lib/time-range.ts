import { localToday } from '@/lib/format'
import type { TimeRange } from '@/services/time/time.types'

/** Period presets of the time report. */
export type TimeRangePreset = 'all' | 'month' | '30d' | '12w' | 'custom'

export const TIME_RANGE_PRESETS: TimeRangePreset[] = ['all', 'month', '30d', '12w', 'custom']

export const TIME_RANGE_LABELS: Record<TimeRangePreset, string> = {
  all: 'Todo el proyecto',
  month: 'Este mes',
  '30d': 'Últimos 30 días',
  '12w': 'Últimas 12 semanas',
  custom: 'Personalizado',
}

/** Search params of the time report (`?range=custom&from=2026-09-01&to=2026-09-30`). */
export interface TimeRangeSearch {
  range?: TimeRangePreset
  from?: string
  to?: string
}

const DATE = /^\d{4}-\d{2}-\d{2}$/

export function validateTimeRangeSearch(search: Record<string, unknown>): TimeRangeSearch {
  const range = TIME_RANGE_PRESETS.find((preset) => preset === search.range)
  const date = (value: unknown) => (typeof value === 'string' && DATE.test(value) ? value : undefined)
  return range === 'custom'
    ? { range, from: date(search.from), to: date(search.to) }
    : { range: range && range !== 'all' ? range : undefined }
}

function isoDaysAgo(days: number) {
  const date = new Date()
  date.setDate(date.getDate() - days)
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-')
}

/** Dates of the API request for the URL search. */
export function toTimeRange(search: TimeRangeSearch): TimeRange {
  const today = localToday()
  switch (search.range) {
    case 'month':
      return { from: `${today.slice(0, 8)}01`, to: today }
    case '30d':
      return { from: isoDaysAgo(29), to: today }
    case '12w':
      return { from: isoDaysAgo(7 * 12 - 1), to: today }
    case 'custom':
      return { from: search.from, to: search.to }
    default:
      return {}
  }
}
