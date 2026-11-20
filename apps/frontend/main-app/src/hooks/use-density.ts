import { useCallback, useSyncExternalStore } from 'react'

export type Density = 'comfortable' | 'compact'

const STORAGE_KEY = 'density'
const CLASS = 'density-compact'

/** The class on <html> is the source of truth: `index.html` sets it before first paint. */
const getDensity = (): Density =>
  document.documentElement.classList.contains(CLASS) ? 'compact' : 'comfortable'

const listeners = new Set<() => void>()

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function setDensity(density: Density) {
  document.documentElement.classList.toggle(CLASS, density === 'compact')
  try {
    localStorage.setItem(STORAGE_KEY, density)
  } catch {
    // Storage unavailable (private mode): the density only lasts for this session
  }
  listeners.forEach((listener) => listener())
}

/** Row density of the tables (compact packs more rows), saved in the browser. */
export function useDensity() {
  const density = useSyncExternalStore(subscribe, getDensity, () => 'comfortable' as const)
  const toggleDensity = useCallback(
    () => setDensity(getDensity() === 'compact' ? 'comfortable' : 'compact'),
    [],
  )
  return { density, toggleDensity }
}
