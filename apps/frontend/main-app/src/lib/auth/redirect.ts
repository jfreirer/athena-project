/**
 * Validates a post-login redirect target. Only same-origin relative paths are allowed
 * to prevent open redirects (e.g. `//evil.com` or `https://evil.com`).
 */
export function sanitizeRedirect(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined
  if (!value.startsWith('/') || value.startsWith('//') || value.startsWith('/\\')) return undefined
  if (value === '/login' || value.startsWith('/login?') || value.startsWith('/login#')) return undefined
  return value
}
