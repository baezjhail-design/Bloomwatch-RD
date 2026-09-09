/**
 * Purpose: New-account form. Collects the person, their company and role, and a
 *          password (with confirmation). The company field is a picker over
 *          existing companies with an inline "add" for a new one. On success,
 *          the parent moves to the verify step.
 * Inputs:  onRegistered(email, cooldownSeconds), onLogin().
 * Outputs: The register <form>.
 */
import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'

import { Button } from '@/components/ui/Button'
import { ApiError } from '@/lib/api'

import { accessApi } from './api'
import { Field, FormError, SelectField } from './Field'
import { ROLES, type Rol } from './types'

interface Props {
  onRegistered: (email: string, cooldownSeconds: number) => void
  onLogin: () => void
}

export function RegisterForm({ onRegistered, onLogin }: Props) {
  const [nombre, setNombre] = useState('')
  const [telefono, setTelefono] = useState('')
  const [email, setEmail] = useState('')
  const [rol, setRol] = useState<Rol>('encargado')
  const [empresa, setEmpresa] = useState('')
  const [nuevaEmpresa, setNuevaEmpresa] = useState('')
  const [addingEmpresa, setAddingEmpresa] = useState(false)
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)

  const empresas = useQuery({ queryKey: ['access', 'empresas'], queryFn: accessApi.empresas })

  const register = useMutation({
    mutationFn: () => {
      const empresaNombre = addingEmpresa ? nuevaEmpresa.trim() : empresa.trim()
      return accessApi.register({
        nombre: nombre.trim(),
        telefono: telefono.trim(),
        email: email.trim(),
        password,
        password_confirm: confirm,
        rol,
        empresa_nombre: empresaNombre,
      })
    },
    onSuccess: (r) => onRegistered(r.email, r.reenvio_disponible_en_s),
  })

  function submit(e: React.FormEvent) {
    e.preventDefault()
    setLocalError(null)
    if (password !== confirm) {
      setLocalError('Las contraseñas no coinciden.')
      return
    }
    if (password.length < 8) {
      setLocalError('La contraseña necesita al menos 8 caracteres.')
      return
    }
    const empresaNombre = addingEmpresa ? nuevaEmpresa.trim() : empresa.trim()
    if (empresaNombre.length < 2) {
      setLocalError('Elegí o agregá el nombre de la empresa.')
      return
    }
    register.mutate()
  }

  const opciones = empresas.data ?? []

  return (
    <form className="flex flex-col gap-3" onSubmit={submit}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field
          label="Nombre del empleado / empresario"
          required
          autoComplete="name"
          value={nombre}
          onChange={(e) => setNombre(e.target.value)}
        />
        <Field
          label="Teléfono"
          type="tel"
          required
          autoComplete="tel"
          placeholder="+1 809 000 0000"
          value={telefono}
          onChange={(e) => setTelefono(e.target.value)}
        />
      </div>

      <Field
        label="Correo electrónico"
        type="email"
        required
        autoComplete="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
      />

      <div className="grid gap-3 sm:grid-cols-2">
        <SelectField label="Rol en la empresa" value={rol} onChange={(e) => setRol(e.target.value as Rol)}>
          {ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </SelectField>

        {addingEmpresa ? (
          <Field
            label="Nueva empresa"
            required
            value={nuevaEmpresa}
            onChange={(e) => setNuevaEmpresa(e.target.value)}
            hint={
              <button
                type="button"
                className="font-semibold text-accent"
                onClick={() => setAddingEmpresa(false)}
              >
                Elegir una existente
              </button>
            }
          />
        ) : (
          <SelectField
            label="Empresa"
            value={empresa}
            onChange={(e) => {
              if (e.target.value === '__add__') {
                setAddingEmpresa(true)
                return
              }
              setEmpresa(e.target.value)
            }}
          >
            <option value="">Seleccioná tu empresa…</option>
            {opciones.map((emp) => (
              <option key={emp.id} value={emp.nombre}>
                {emp.nombre}
              </option>
            ))}
            <option value="__add__">+ Agregar empresa nueva</option>
          </SelectField>
        )}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <Field
          label="Contraseña"
          type="password"
          required
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <Field
          label="Confirmar contraseña"
          type="password"
          required
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => setConfirm(e.target.value)}
        />
      </div>

      {(localError || register.isError) && (
        <FormError>
          {localError ??
            (register.error instanceof ApiError
              ? register.error.message
              : 'No se pudo crear la cuenta.')}
        </FormError>
      )}

      <Button
        type="submit"
        variant="primary"
        ripple
        className="mt-1 w-full py-2.5 text-[13px]"
        disabled={register.isPending}
      >
        {register.isPending ? 'Creando cuenta…' : 'Crear cuenta'}
      </Button>

      <p className="text-center text-[12px] text-ink-3">
        ¿Ya tenés cuenta?{' '}
        <button type="button" onClick={onLogin} className="font-semibold text-accent">
          Ingresá
        </button>
      </p>
    </form>
  )
}
