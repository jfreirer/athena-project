import { useCallback, useSyncExternalStore } from 'react'

export type Theme = 'light' | 'dark'

const STORAGE_KEY = 'theme'

/** The class on <html> is the source of truth: `index.html` sets it before first paint. */
const getTheme = (): Theme =>
  document.documentElement.classList.contains('dark') ? 'dark' : 'light'

const listeners = new Set<() => void>()

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function setTheme(theme: Theme) {
  document.documentElement.classList.toggle('dark', theme === 'dark')
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // Storage unavailable (private mode): the theme only lasts for this session
  }
  listeners.forEach((listener) => listener())
}

/** Light or dark theme, saved in the browser. Every component using it stays in sync. */
export function useTheme() {
  const theme = useSyncExternalStore(subscribe, getTheme, () => 'dark' as const)
  const toggleTheme = useCallback(() => setTheme(getTheme() === 'dark' ? 'light' : 'dark'), [])
  return { theme, toggleTheme }
}
