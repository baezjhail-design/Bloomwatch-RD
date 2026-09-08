/**
 * Purpose: The full-page access screen shown before the dashboard. Left: the
 *          blueprint panel. Right: a frosted card that switches between login,
 *          register and verify. Sign-in hands the session to the gate.
 * Inputs:  onAuthed(session) from the gate.
 * Outputs: The screen element.
 */
import { useState } from 'react'

import type { SesionResult } from './types'
import { BlueprintPanel } from './BlueprintPanel'
import { LoginForm } from './LoginForm'
import { RegisterForm } from './RegisterForm'
import { VerifyForm } from './VerifyForm'

type Mode =
  | { kind: 'login' }
  | { kind: 'register' }
  | { kind: 'verify'; email: string; cooldown: number }

const TITLES: Record<Mode['kind'], { title: string; sub: string }> = {
  login: { title: 'Ingresá a tu panel', sub: 'Monitoreo del cultivo, en una pantalla.' },
  register: { title: 'Creá tu cuenta', sub: 'Para vos y tu equipo de finca.' },
  verify: { title: 'Confirmá tu correo', sub: 'Un paso y entrás al panel.' },
}

export function AuthScreen({ onAuthed }: { onAuthed: (s: SesionResult) => void }) {
  const [mode, setMode] = useState<Mode>({ kind: 'login' })
  const step = mode.kind === 'verify' ? 2 : 1
  const meta = TITLES[mode.kind]

  return (
    <div className="min-h-screen w-full bg-app">
      <div className="mx-auto grid min-h-screen max-w-[1160px] grid-cols-[1.05fr_1fr] shadow-[var(--shadow-pop)] max-[900px]:grid-cols-1">
        <BlueprintPanel step={step as 1 | 2 | 3} />

        <main className="glass reg flex flex-col justify-center border-l-0 px-9 py-10 max-[900px]:px-6 max-[900px]:py-8">
          <div className="mx-auto w-full max-w-[400px]">
            <span className="font-[Fira_Code,monospace] text-[11px] text-ink-3">
              {mode.kind === 'register' ? '02' : mode.kind === 'verify' ? '03' : '01'}
            </span>
            <h1 className="mt-1 text-[20px] font-semibold text-ink">{meta.title}</h1>
            <p className="mt-1 mb-6 text-[12.5px] text-ink-3">{meta.sub}</p>

            {mode.kind === 'login' && (
              <LoginForm
                onAuthed={onAuthed}
                onNeedsVerify={(email) => setMode({ kind: 'verify', email, cooldown: 0 })}
                onRegister={() => setMode({ kind: 'register' })}
              />
            )}
            {mode.kind === 'register' && (
              <RegisterForm
                onRegistered={(email, cooldown) => setMode({ kind: 'verify', email, cooldown })}
                onLogin={() => setMode({ kind: 'login' })}
              />
            )}
            {mode.kind === 'verify' && (
              <VerifyForm
                email={mode.email}
                initialCooldown={mode.cooldown}
                onAuthed={onAuthed}
                onBack={() => setMode({ kind: 'login' })}
              />
            )}
          </div>
        </main>
      </div>
    </div>
  )
}
