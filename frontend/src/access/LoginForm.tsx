/**
 * Purpose: Sign-in form. On success hands the session up; if the account exists
 *          but is not verified, routes to the verify step with the e-mail kept.
 * Inputs:  onAuthed(session), onNeedsVerify(email), onRegister().
 * Outputs: The login <form>.
 */
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { Button } from '@/components/ui/Button'
import { ApiError } from '@/lib/api'

import { accessApi } from './api'
import { Field, FormError } from './Field'
import type { SesionResult } from './types'

interface Props {
  onAuthed: (s: SesionResult) => void
  onNeedsVerify: (email: string) => void
  onRegister: () => void
}

export function LoginForm({ onAuthed, onNeedsVerify, onRegister }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  const login = useMutation({
    mutationFn: () => accessApi.login(email.trim(), password),
    onSuccess: onAuthed,
    onError: (err) => {
      if (err instanceof ApiError && err.status === 403) onNeedsVerify(email.trim())
    },
  })

  return (
    <form
      className="flex flex-col gap-3.5"
      onSubmit={(e) => {
        e.preventDefault()
        login.mutate()
      }}
    >
      <Field
        label="Correo electrónico"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />
      <Field
        label="Contraseña"
        type="password"
        autoComplete="current-password"
        required
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />

      {login.isError && !(login.error instanceof ApiError && login.error.status === 403) && (
        <FormError>
          {login.error instanceof Error ? login.error.message : 'No se pudo ingresar.'}
        </FormError>
      )}

      <Button
        type="submit"
        variant="primary"
        ripple
        className="mt-1 w-full py-2.5 text-[13px]"
        disabled={login.isPending}
      >
        {login.isPending ? 'Ingresando…' : 'Ingresar'}
      </Button>

      <p className="text-center text-[12px] text-ink-3">
        ¿Todavía no tenés cuenta?{' '}
        <button type="button" onClick={onRegister} className="font-semibold text-accent">
          Creá una
        </button>
      </p>
    </form>
  )
}
