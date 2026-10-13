import type { ApiError } from './api-error'

type UnauthorizedHandler = (error: ApiError) => void

let handler: UnauthorizedHandler | null = null

/** Registers the app-wide handler for 401 responses (wired up in `main.tsx`). */
export function setUnauthorizedHandler(next: UnauthorizedHandler | null) {
  handler = next
}

export function notifyUnauthorized(error: ApiError) {
  handler?.(error)
}
