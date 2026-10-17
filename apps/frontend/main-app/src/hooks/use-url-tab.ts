import { useNavigate, useSearch } from '@tanstack/react-router'

/** Search params of a page with tabs (`?tab=security`). */
export interface TabSearch {
  tab?: string
}

/**
 * For a route's `validateSearch`: keeps `tab` only if it is one of `tabs` (the first
 * one is the default and is not written to the URL).
 */
export const tabSearch =
  (tabs: readonly string[]) =>
  (search: Record<string, unknown>): TabSearch => {
    const tab = typeof search.tab === 'string' ? search.tab : undefined
    return { tab: tab && tab !== tabs[0] && tabs.includes(tab) ? tab : undefined }
  }

/**
 * Active tab of the current page, kept in the URL so it survives reloads and can be
 * linked. `tabs[0]` is the default.
 */
export function useUrlTab<T extends string>(tabs: readonly T[]) {
  const search: TabSearch = useSearch({ strict: false })
  const navigate = useNavigate()
  const tab = (tabs.includes(search.tab as T) ? search.tab : tabs[0]) as T

  const setTab = (next: T) =>
    void navigate({
      to: '.',
      search: (previous: TabSearch) => ({
        ...previous,
        tab: next === tabs[0] ? undefined : next,
      }),
      replace: true,
    })

  return [tab, setTab] as const
}
