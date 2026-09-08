/**
 * Purpose: Thin typed fetch wrapper for the Bloom Watch RD backend. All UI data
 *          access goes through here so base URL, JSON parsing, and error shape
 *          are handled in one place.
 * Inputs:  A path beginning with "/api/..." plus optional fetch init.
 * Outputs: The parsed JSON body typed as T, or a thrown ApiError with the HTTP
 *          status and any backend "detail" message.
 *
 * In dev, Vite proxies "/api" to http://localhost:8000 (see vite.config.ts). In
 * production main.py serves the frontend and the API from the same origin, so a
 * relative base works in both.
 */

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// Session bearer token, set by the access layer after login/verify. Attached to
// every request so protected endpoints work; harmless on the open ones.
let authToken: string | null = null

export function setAuthToken(token: string | null): void {
  authToken = token
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  return request<T>(path, { method: 'GET', ...init })
}

export async function apiPost<T>(
  path: string,
  body?: unknown,
  init?: RequestInit,
): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    ...init,
  })
}

export async function apiPut<T>(
  path: string,
  body?: unknown,
  init?: RequestInit,
): Promise<T> {
  return request<T>(path, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    ...init,
  })
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  const headers = new Headers(init.headers)
  if (authToken) headers.set('Authorization', `Bearer ${authToken}`)

  let res: Response
  try {
    res = await fetch(path, { ...init, headers })
  } catch {
    throw new ApiError(0, 'No se pudo contactar al servidor de Bloom Watch.')
  }

  const text = await res.text()
  const data = text ? safeParse(text) : null

  if (!res.ok) {
    const detail =
      (data && typeof data === 'object' && 'detail' in data
        ? String((data as { detail: unknown }).detail)
        : null) ?? `Error ${res.status} al consultar ${path}`
    throw new ApiError(res.status, detail)
  }

  return data as T
}

function safeParse(text: string): unknown {
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}
