/**
 * Purpose: The auth context and its hook. Kept apart from the provider component
 *          so the provider file only exports a component (Fast Refresh).
 * Inputs:  none.
 * Outputs: AuthCtx (for the provider) and useAuth().
 */
import { createContext, useContext } from 'react'

import type { CuentaPublica, SesionResult } from './types'

export interface AuthValue {
  cuenta: CuentaPublica | null
  status: 'checking' | 'anon' | 'authed'
  signIn: (session: SesionResult) => void
  signOut: () => void
}

export const AuthCtx = createContext<AuthValue | null>(null)

export function useAuth(): AuthValue {
  const v = useContext(AuthCtx)
  if (!v) throw new Error('useAuth fuera de <AuthProvider>')
  return v
}
