import { ApiError } from './api-error'

/** Messages shown for any request, unless the caller overrides them. */
const DEFAULT_MESSAGES: Partial<Record<number, string>> = {
  403: 'No tienes permisos para realizar esta acción.',
  404: 'El elemento ya no existe. Recarga la página.',
}

export type ErrorMessages = Partial<Record<number, string>>

/**
 * User-facing (Spanish) message for a failed request. `messages` maps status codes
 * to messages for the specific action (e.g. `{ 409: 'Ese dominio ya está en uso.' }`).
 */
export function getErrorMessage(error: unknown, messages: ErrorMessages = {}): string {
  if (error instanceof ApiError) {
    const message = messages[error.status] ?? DEFAULT_MESSAGES[error.status]
    if (message) return message
    if (error.status >= 500) return 'El servidor no está disponible en este momento. Inténtalo más tarde.'
    return error.message
  }
  return 'No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.'
}

/** Whether the API answered "the user is not allowed" (403). */
export function isForbidden(error: unknown) {
  return error instanceof ApiError && error.status === 403
}
