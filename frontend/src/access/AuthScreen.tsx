/**
 * Purpose: The full-page access screen shown before the dashboard. A drifting
 *          field backdrop; over it, a frosted instrument that tilts toward the
 *          cursor. Left: the blueprint panel. Right: a glass card that switches
 *          between login, register and verify. Sign-in hands the session to the
 *          gate.
 * Inputs:  onAuthed(session) from the gate.
 * Outputs: The screen element.
 */
import { useEffect, useRef, useState } from 'react'

import type { SesionResult } from './types'
import { AuthBackdrop } from './AuthBackdrop'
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

  const rootRef = useRef<HTMLDivElement>(null)
  const tiltRef = useRef<HTMLDivElement>(null)
  const backdropRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    const fine = window.matchMedia?.('(pointer: fine)').matches
    if (reduce || !fine) return
    const root = rootRef.current
    const tilt = tiltRef.current
    const bd = backdropRef.current
    if (!root || !tilt || !bd) return

    const onMove = (e: PointerEvent) => {
      const r = root.getBoundingClientRect()
      const nx = (e.clientX - r.left) / r.width - 0.5
      const ny = (e.clientY - r.top) / r.height - 0.5
      tilt.style.transform = `rotateX(${(-ny * 5).toFixed(2)}deg) rotateY(${(nx * 6).toFixed(2)}deg)`
      bd.style.transform = `translate(${(-nx * 14).toFixed(1)}px, ${(-ny * 12).toFixed(1)}px)`
    }
    const onLeave = () => {
      tilt.style.transform = ''
      bd.style.transform = ''
    }
    root.addEventListener('pointermove', onMove)
    root.addEventListener('pointerleave', onLeave)
    return () => {
      root.removeEventListener('pointermove', onMove)
      root.removeEventListener('pointerleave', onLeave)
    }
  }, [])

  return (
    <div ref={rootRef} className="relative min-h-screen w-full overflow-hidden bg-app [perspective:1500px]">
      <div ref={backdropRef} className="absolute inset-0 transition-transform duration-300 ease-[var(--ease)]">
        <AuthBackdrop />
      </div>

      <div className="relative z-10 grid min-h-screen place-items-center px-6 py-10">
        <div ref={tiltRef} className="bw-tilt">
          <div className="bw-floaty grid w-[min(1160px,94vw)] grid-cols-[1.05fr_1fr] overflow-hidden rounded-[14px] shadow-[var(--shadow-pop)] max-[900px]:grid-cols-1">
            <BlueprintPanel step={step as 1 | 2 | 3} />

            <main className="glass reg flex flex-col justify-center border-l-0 px-9 py-10 max-[900px]:px-6 max-[900px]:py-8">
              <div key={mode.kind} className="bw-rise mx-auto w-full max-w-[400px]">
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
      </div>
    </div>
  )
}
