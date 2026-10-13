const TOKEN_STORAGE_KEY = 'athena.access_token'

/** Treat the token as expired slightly before its real `exp` to absorb clock skew and latency. */
const EXPIRY_LEEWAY_MS = 10_000

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY)
  } catch {
    return null
  }
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token)
}

export function clearToken() {
  try {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
  } catch {
    // Storage unavailable: nothing to clear.
  }
}

function decodeBase64Url(value: string) {
  const base64 = value.replace(/-/g, '+').replace(/_/g, '/')
  const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=')
  return atob(padded)
}

/**
 * Returns the JWT expiration as epoch milliseconds, or `null` if the token is malformed.
 * The signature is NOT verified here: the backend remains the source of truth.
 */
export function getTokenExpiry(token: string): number | null {
  try {
    const [, payload] = token.split('.')
    if (!payload) return null
    const claims: unknown = JSON.parse(decodeBase64Url(payload))
    if (claims && typeof claims === 'object' && 'exp' in claims && typeof claims.exp === 'number') {
      return claims.exp * 1000
    }
    return null
  } catch {
    return null
  }
}

/** Milliseconds until the token should be considered expired (may be negative). */
export function getTokenRemainingMs(token: string): number | null {
  const expiry = getTokenExpiry(token)
  return expiry === null ? null : expiry - EXPIRY_LEEWAY_MS - Date.now()
}

export function isTokenValid(token: string | null): token is string {
  if (!token) return false
  const remaining = getTokenRemainingMs(token)
  return remaining !== null && remaining > 0
}

/**
 * Subscribes to token changes made in OTHER tabs (the `storage` event never fires in
 * the tab that performed the change).
 */
export function subscribeToTokenChangesFromOtherTabs(listener: (token: string | null) => void) {
  const onStorage = (event: StorageEvent) => {
    // `key === null` means `localStorage.clear()` was called.
    if (event.key === TOKEN_STORAGE_KEY || event.key === null) {
      listener(getToken())
    }
  }
  window.addEventListener('storage', onStorage)
  return () => window.removeEventListener('storage', onStorage)
}
