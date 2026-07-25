import { ApiError } from './api-error'

type QueryParams = Record<string, string | number | boolean | undefined>

type RequestOptions = Omit<RequestInit, 'body'> & {
  params?: object
  body?: unknown
}

function buildUrl(baseUrl: string, path: string, params?: object) {
  const url = new URL(path.replace(/^\//, ''), baseUrl.endsWith('/') ? baseUrl : `${baseUrl}/`)
  if (params) {
    for (const [key, value] of Object.entries(params as QueryParams)) {
      if (value !== undefined) url.searchParams.set(key, String(value))
    }
  }
  return url.toString()
}

export function createApiClient(baseUrl: string) {
  async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
    const { params, body, headers, ...rest } = options

    const response = await fetch(buildUrl(baseUrl, path, params), {
      ...rest,
      headers: {
        'Content-Type': 'application/json',
        ...headers,
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })

    if (!response.ok) {
      const errorBody = await response.json().catch(() => undefined)
      throw new ApiError(
        errorBody?.message ?? response.statusText,
        response.status,
        errorBody,
      )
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
    delete: <T>(path: string, options?: RequestOptions) =>
      request<T>(path, { ...options, method: 'DELETE' }),
  }
}
