/**
 * Purpose: Locale-aware formatting helpers (es-DO) shared across the dashboard so
 *          numbers, percentages, dates and relative times render consistently.
 * Inputs:  Raw numbers / ISO date strings from the backend.
 * Outputs: Display strings.
 */

const LOCALE = 'es-DO'

export function num(value: number, digits = 0): string {
  return value.toLocaleString(LOCALE, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

export function pct(value: number, digits = 0): string {
  return `${num(value, digits)}%`
}

export function signed(value: number, digits = 1): string {
  const sign = value > 0 ? '+' : value < 0 ? '−' : ''
  return `${sign}${num(Math.abs(value), digits)}`
}

/** Parse an ISO string; a date-only value ("2026-08-24") is read as local
 *  midnight, not UTC, so it never shifts a day under a negative timezone. */
function parseIso(iso: string): Date {
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.exec(iso)
  if (dateOnly) {
    const [y, m, d] = iso.split('-').map(Number)
    return new Date(y, m - 1, d)
  }
  return new Date(iso)
}

export function dateShort(iso: string): string {
  return parseIso(iso).toLocaleDateString(LOCALE, {
    day: '2-digit',
    month: 'short',
  })
}

export function dateTime(iso: string): string {
  return parseIso(iso).toLocaleString(LOCALE, {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** "hace 12 min" / "hace 3 h" style relative time, past only. */
export function ago(iso: string, now: number = Date.now()): string {
  const seconds = Math.max(0, Math.round((now - new Date(iso).getTime()) / 1000))
  if (seconds < 60) return `hace ${seconds} s`
  const minutes = Math.round(seconds / 60)
  if (minutes < 60) return `hace ${minutes} min`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `hace ${hours} h`
  const days = Math.round(hours / 24)
  return `hace ${days} d`
}
