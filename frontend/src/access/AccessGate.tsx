/**
 * Purpose: Stands in front of the whole app. While the stored session is being
 *          checked it shows a quiet splash; with no valid session it shows the
 *          access screen; once signed in it renders the app.
 * Inputs:  children (the app).
 * Outputs: Either the splash, the AuthScreen, or children.
 */
import type { ReactNode } from 'react'

import './access.css'
import { AuthProvider } from './AuthProvider'
import { AuthScreen } from './AuthScreen'
import { useAuth } from './useAuth'

function Splash() {
  return (
    <div className="grid min-h-screen place-items-center bg-app">
      <div className="flex items-center gap-2.5 text-[12px] text-ink-3">
        <span className="grid size-7 place-items-center border-[1.5px] border-accent text-accent">
          <svg viewBox="0 0 24 24" className="size-3.5" fill="none" stroke="currentColor" strokeWidth={2}>
            <path d="M12 2v20M2 12h20M5 5l14 14M19 5L5 19" />
          </svg>
        </span>
        Cargando Bloom Watch RD…
      </div>
    </div>
  )
}

function Inner({ children }: { children: ReactNode }) {
  const { status, signIn } = useAuth()
  if (status === 'checking') return <Splash />
  if (status === 'anon') return <AuthScreen onAuthed={signIn} />
  return <>{children}</>
}

export function AccessGate({ children }: { children: ReactNode }) {
  return (
    <AuthProvider>
      <Inner>{children}</Inner>
    </AuthProvider>
  )
}
