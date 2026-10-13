const ACTIVE_ORGANIZATION_STORAGE_KEY = 'athena.active_organization_id'

const listeners = new Set<() => void>()

function emitChange() {
  for (const listener of listeners) listener()
}

export function getActiveOrganizationId(): string | null {
  try {
    return localStorage.getItem(ACTIVE_ORGANIZATION_STORAGE_KEY)
  } catch {
    return null
  }
}

export function setActiveOrganizationId(organizationId: string | null) {
  if (organizationId === getActiveOrganizationId()) return
  try {
    if (organizationId) {
      localStorage.setItem(ACTIVE_ORGANIZATION_STORAGE_KEY, organizationId)
    } else {
      localStorage.removeItem(ACTIVE_ORGANIZATION_STORAGE_KEY)
    }
  } catch {
    // Storage unavailable: the selection just won't persist.
  }
  emitChange()
}

/** Subscribes to changes in this tab and in other tabs. Compatible with `useSyncExternalStore`. */
export function subscribeToActiveOrganization(listener: () => void) {
  listeners.add(listener)
  const onStorage = (event: StorageEvent) => {
    if (event.key === ACTIVE_ORGANIZATION_STORAGE_KEY || event.key === null) listener()
  }
  window.addEventListener('storage', onStorage)
  return () => {
    listeners.delete(listener)
    window.removeEventListener('storage', onStorage)
  }
}
