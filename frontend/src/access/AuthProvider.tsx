/**
 * Purpose: Holds the current session. On mount, if a token is stored it resolves
 *          it against /api/access/me; otherwise it starts anonymous. Exposes the
 *          account plus sign-in / sign-out to the tree.
 * Inputs:  children.
 * Outputs: <AuthProvider>.
 */
import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'

import { accessApi, loadToken, storeToken } from './api'
import type { CuentaPublica, SesionResult } from './types'
import { AuthCtx, type AuthValue } from './useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [cuenta, setCuenta] = useState<CuentaPublica | null>(null)
  const [status, setStatus] = useState<AuthValue['status']>(() =>
    loadToken() ? 'checking' : 'anon',
  )

  useEffect(() => {
    const token = loadToken()
    if (!token) return
    storeToken(token) // push into lib/api's request header
    let cancelled = false
    accessApi
      .me()
      .then((c) => {
        if (cancelled) return
        setCuenta(c)
        setStatus('authed')
      })
      .catch(() => {
        if (cancelled) return
        storeToken(null)
        setStatus('anon')
      })
    return () => {
      cancelled = true
    }
  }, [])

  const signIn = useCallback((session: SesionResult) => {
    storeToken(session.token)
    setCuenta(session.cuenta)
    setStatus('authed')
  }, [])

  const signOut = useCallback(() => {
    void accessApi.logout().catch(() => {})
    storeToken(null)
    setCuenta(null)
    setStatus('anon')
  }, [])

  const value = useMemo<AuthValue>(
    () => ({ cuenta, status, signIn, signOut }),
    [cuenta, status, signIn, signOut],
  )
  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}
