import { useEffect, useRef } from 'react'
import { useNavigate } from '@tanstack/react-router'

import {
  adminNavItems,
  filterNavItems,
  organizationNavItems,
  workspaceNavItems,
} from '@/components/nav-items'
import { usePermissions } from '@/hooks/use-permissions'

/** How long "G" waits for the key that says where to go. */
const SEQUENCE_MS = 1200

const isTyping = (target: EventTarget | null) =>
  target instanceof HTMLElement &&
  (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))

/**
 * Go-to shortcuts in the style of Linear: "G" and then the key of a page (G P: projects).
 * Ignored while typing, with modifiers, or when the user cannot open the page.
 */
export function useGoToShortcuts() {
  const navigate = useNavigate()
  const { can, isSuperadmin } = usePermissions()
  const armed = useRef<number | undefined>(undefined)

  useEffect(() => {
    const targets = new Map<string, NonNullable<(typeof workspaceNavItems)[number]['to']>>()
    const items = [
      ...filterNavItems(workspaceNavItems, can),
      ...filterNavItems(organizationNavItems, can),
      ...(isSuperadmin ? filterNavItems(adminNavItems, can) : []),
    ]
    for (const item of items) {
      for (const entry of item.items ?? [item]) {
        if (entry.shortcut && entry.to) targets.set(entry.shortcut, entry.to)
      }
    }

    const disarm = () => {
      window.clearTimeout(armed.current)
      armed.current = undefined
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey || event.repeat) return
      if (isTyping(event.target)) return
      const key = event.key.toLowerCase()
      if (armed.current === undefined) {
        if (key === 'g') armed.current = window.setTimeout(disarm, SEQUENCE_MS)
        return
      }
      const to = targets.get(key)
      disarm()
      if (to) {
        event.preventDefault()
        void navigate({ to })
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      disarm()
    }
  }, [can, isSuperadmin, navigate])
}
