import { ApiError } from './api-error'

type QueryValue = string | number | boolean
/** Arrays are sent as repeated params (`?status=a&status=b`). */
type QueryParams = Record<string, QueryValue | QueryValue[] | undefined>

export type RequestOptions = Omit<RequestInit, 'body'> & {
  params?: object
  body?: unknown
  /** Do not attach the `Authorization` header (e.g. for the login request). */
  skipAuth?: boolean
  /**
   * Do not call the client's `onUnauthorized` callback on a 401 response.
   * Use it when the caller handles the 401 itself.
   */
  skipUnauthorizedHandler?: boolean
}

export interface ApiClientConfig {
  /** Returns the current access token, if any. */
  getToken?: () => string | null
  /** Extra headers added to every request (per-request headers take precedence). */
  getHeaders?: () => Record<string, string>
  /** Called when an authenticated request receives a 401 response. */
  onUnauthorized?: (error: ApiError) => void
}

function buildUrl(baseUrl: string, path: string, params?: object) {
  const url = new URL(path.replace(/^\//, ''), baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`)
  if (params) {
    for (const [key, value] of Object.entries(params as QueryParams)) {
      if (Array.isArray(value)) {
        for (const item of value) url.searchParams.append(key, String(item))
      } else if (value !== undefined) {
        url.searchParams.set(key, String(value))
      }
    }
  }
  return url.toString()
}

/** `URLSearchParams`, `FormData` and `Blob` bodies are sent as-is so fetch sets the right Content-Type. */
function isRawBody(body: unknown): body is URLSearchParams | FormData | Blob {
  return body instanceof URLSearchParams || body instanceof FormData || body instanceof Blob
}

/**
 * Extracts a human readable message from an error body.
 * Supports FastAPI's `{ detail: string }` and `{ detail: [{ msg }] }` (422) shapes,
 * plus a generic `{ message: string }`.
 */
function extractErrorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === 'object') {
    if ('detail' in body) {
      const { detail } = body
      if (typeof detail === 'string') return detail
      if (Array.isArray(detail)) {
        const messages = detail
          .map((item: unknown) =>
            item && typeof item === 'object' && 'msg' in item && typeof item.msg === 'string'
              ? item.msg
              : undefined,
          )
          .filter((message): message is string => !!message)
        if (messages.length) return messages.join('. ')
      }
    }
    if ('message' in body && typeof body.message === 'string') return body.message
  }
  return fallback
}

export function createApiClient(baseUrl: string, config: ApiClientConfig = {}) {
  async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { params, body, headers, skipAuth, skipUnauthorizedHandler, ...rest } = options

    const requestHeaders = new Headers(config.getHeaders?.())
    if (body !== undefined && !isRawBody(body)) {
      requestHeaders.set('Content-Type', 'application/json')
    }
    const token = skipAuth ? null : config.getToken?.()
    if (token) requestHeaders.set('Authorization', `Bearer ${token}`)
    new Headers(headers).forEach((value, key) => requestHeaders.set(key, value))

    const response = await fetch(buildUrl(baseUrl, path, params), {
      ...rest,
      headers: requestHeaders,
      body: body === undefined ? undefined : isRawBody(body) ? body : JSON.stringify(body),
    })

    if (!response.ok) {
      const errorBody: unknown = await response.json().catch(() => undefined)
      const error = new ApiError(
        extractErrorMessage(errorBody, response.statusText || `HTTP ${response.status}`),
        response.status,
        errorBody,
      )
      if (response.status === 401 && !skipAuth && !skipUnauthorizedHandler) {
        config.onUnauthorized?.(error)
      }
      throw error
    }

    if (response.status === 204) return undefined as T
    return response.json() as Promise<T>
  }

  return {
    get: <T>(path: string, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'GET' }),
    post: <T>(path: string, body?: unknown, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'POST', body }),
    put: <T>(path: string, body?: unknown, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'PUT', body }),
    patch: <T>(path: string, body?: unknown, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'PATCH', body }),
    delete: <T>(path: string, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'DELETE' }),
  }
}
