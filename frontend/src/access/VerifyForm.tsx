/**
 * Purpose: E-mail verification step. A 6-digit code field and a "resend" action
 *          that stays disabled behind a 5:00 countdown. On success the session
 *          is handed up and the dashboard loads.
 * Inputs:  email, initialCooldown (seconds), onAuthed(session), onBack().
 * Outputs: The verify <form>.
 */
import { useMutation } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'

import { Button } from '@/components/ui/Button'
import { ApiError } from '@/lib/api'

import { accessApi } from './api'
import { Field, FormError } from './Field'
import type { SesionResult } from './types'

function mmss(total: number): string {
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

interface Props {
  email: string
  initialCooldown: number
  onAuthed: (s: SesionResult) => void
  onBack: () => void
}

export function VerifyForm({ email, initialCooldown, onAuthed, onBack }: Props) {
  const [codigo, setCodigo] = useState('')
  const [cooldown, setCooldown] = useState(Math.max(0, initialCooldown))
  const [notice, setNotice] = useState<string | null>(null)
  const timer = useRef<number | undefined>(undefined)

  useEffect(() => {
    timer.current = window.setInterval(() => {
      setCooldown((c) => (c > 0 ? c - 1 : 0))
    }, 1000)
    return () => window.clearInterval(timer.current)
  }, [])

  const verify = useMutation({
    mutationFn: () => accessApi.verify(email, codigo.trim()),
    onSuccess: onAuthed,
  })

  const resend = useMutation({
    mutationFn: () => accessApi.resend(email),
    onSuccess: (r) => {
      setCooldown(Math.max(1, r.reenvio_disponible_en_s || 300))
      setNotice('Reenviamos el código a tu correo.')
    },
    onError: (err) => {
      if (err instanceof ApiError && err.status === 429) {
        const retry = Number((err.message.match(/(\d+)/) ?? [])[1] ?? 60)
        setCooldown(retry)
      }
    },
  })

  return (
    <form
      className="flex flex-col gap-3.5"
      onSubmit={(e) => {
        e.preventDefault()
        verify.mutate()
      }}
    >
      <p className="text-[13px] leading-relaxed text-ink-2">
        Enviamos un código de 6 dígitos a{' '}
        <span className="font-semibold text-ink">{email}</span>. Ingresalo abajo o abrí
        el enlace del correo.
      </p>

      <Field
        label="Código de verificación"
        inputMode="numeric"
        pattern="[0-9]*"
        maxLength={6}
        required
        autoFocus
        value={codigo}
        onChange={(e) => setCodigo(e.target.value.replace(/\D/g, '').slice(0, 6))}
        className="text-center font-[Fira_Code,monospace] text-[20px] tracking-[0.5em]"
      />

      {notice && <p className="text-[12px] text-ok">{notice}</p>}
      {verify.isError && (
        <FormError>
          {verify.error instanceof Error ? verify.error.message : 'Código inválido.'}
        </FormError>
      )}

      <Button
        type="submit"
        variant="primary"
        ripple
        className="w-full py-2.5 text-[13px]"
        disabled={verify.isPending || codigo.length !== 6}
      >
        {verify.isPending ? 'Verificando…' : 'Verificar y entrar'}
      </Button>

      <div className="flex items-center justify-between text-[12px] text-ink-3">
        <button type="button" onClick={onBack} className="font-semibold text-accent">
          ← Volver
        </button>
        <button
          type="button"
          onClick={() => resend.mutate()}
          disabled={cooldown > 0 || resend.isPending}
          className="font-semibold text-accent disabled:text-ink-4"
        >
          {cooldown > 0 ? `Reenviar en ${mmss(cooldown)}` : 'Reenviar código'}
        </button>
      </div>
    </form>
  )
}
