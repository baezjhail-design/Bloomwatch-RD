/**
 * Purpose: Types for the access (login / register / verify) subsystem, mirroring
 *          backend/app/access/models.py.
 */

export type Rol = 'propietario' | 'encargado' | 'tecnico' | 'operario'

export const ROLES: { value: Rol; label: string }[] = [
  { value: 'propietario', label: 'Propietario / Empresario' },
  { value: 'encargado', label: 'Encargado de finca' },
  { value: 'tecnico', label: 'Técnico agrícola' },
  { value: 'operario', label: 'Operario de campo' },
]

export interface Empresa {
  id: string
  nombre: string
  creada_en: string
}

export interface CuentaPublica {
  id: string
  nombre: string
  email: string
  telefono: string
  rol: Rol
  empresa_id: string
  empresa_nombre: string
  verificado: boolean
}

export interface SesionResult {
  token: string
  expira_en: string
  cuenta: CuentaPublica
}

export interface RegisterResult {
  email: string
  mensaje: string
  reenvio_disponible_en_s: number
}

export interface RegisterPayload {
  nombre: string
  telefono: string
  email: string
  password: string
  password_confirm: string
  rol: Rol
  empresa_nombre: string
}
