/**
 * Purpose: Calls to the /api/access endpoints plus the localStorage helpers for
 *          the session token. Kept separate from lib/api.ts so the access flow
 *          has no import cycle with the gate.
 */
import { apiGet, apiPost, setAuthToken } from '@/lib/api'

import type {
  CuentaPublica,
  Empresa,
  RegisterPayload,
  RegisterResult,
  SesionResult,
} from './types'

const TOKEN_KEY = 'bw.access.token'

export function loadToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function storeToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* private mode / disabled storage: session lives for this tab only */
  }
  setAuthToken(token)
}

export const accessApi = {
  register: (body: RegisterPayload) =>
    apiPost<RegisterResult>('/api/access/register', body),
  verify: (email: string, codigo: string) =>
    apiPost<SesionResult>('/api/access/verify', { email, codigo }),
  resend: (email: string) =>
    apiPost<RegisterResult>('/api/access/resend', { email }),
  login: (email: string, password: string) =>
    apiPost<SesionResult>('/api/access/login', { email, password }),
  logout: () => apiPost<void>('/api/access/logout'),
  me: () => apiGet<CuentaPublica>('/api/access/me'),
  empresas: () => apiGet<Empresa[]>('/api/access/empresas'),
  crearEmpresa: (nombre: string) =>
    apiPost<Empresa>('/api/access/empresas', { nombre }),
}
