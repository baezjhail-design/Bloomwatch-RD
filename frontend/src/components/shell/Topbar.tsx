/**
 * Purpose: Top bar of the main column. Shows the active screen's title and
 *          one-line blurb, a "last updated" clock, an alert bell with the
 *          unacknowledged count, and the operator avatar.
 * Inputs:  Active route (to resolve title/blurb from NAV_ITEMS); alert count
 *          from the /api/alertas query.
 * Outputs: The <header> element.
 */
import { useQuery } from '@tanstack/react-query'
import { Bell } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'

import { useAuth } from '@/access/useAuth'
import { NAV_ITEMS } from '@/app/nav'
import { apiGet } from '@/lib/api'
import { ago } from '@/lib/format'

import { MobileNav } from './MobileNav'

interface AlertaRow {
  id: string
  reconocida: boolean
}

export function Topbar() {
  const { pathname } = useLocation()
  const active =
    NAV_ITEMS.find((item) =>
      item.path === '/' ? pathname === '/' : pathname.startsWith(item.path),
    ) ?? NAV_ITEMS[0]

  const { data: alertas } = useQuery({
    queryKey: ['alertas', 'topbar'],
    queryFn: () => apiGet<AlertaRow[]>('/api/alertas?limit=200'),
  })
  const pending = alertas?.filter((a) => !a.reconocida).length ?? 0

  return (
    <header className="glass z-10 flex flex-wrap items-center gap-x-4 gap-y-2 border-x-0 border-t-0 px-4 py-3 sm:px-6">
      <div className="min-[900px]:hidden">
        <MobileNav />
      </div>
      <div className="min-w-0">
        <h1 className="text-[17px] font-semibold tracking-[0.01em]">{active.label}</h1>
        <p className="mt-0.5 hidden text-[11.5px] text-ink-3 sm:block">{active.blurb}</p>
      </div>

      <div className="ml-auto flex items-center gap-3.5">
        <UpdatedClock />
        <button
          type="button"
          className="relative grid size-8 place-items-center rounded-[7px] border border-hair-2 bg-panel-solid text-ink-2 transition-colors hover:text-ink"
          aria-label={`${pending} alertas sin reconocer`}
        >
          <Bell className="size-[15px]" strokeWidth={2} />
          {pending > 0 && (
            <span className="absolute -right-1.5 -top-1.5 grid h-4 min-w-4 place-items-center rounded-full bg-crit px-1 text-[11px] font-bold leading-none text-white">
              {pending}
            </span>
          )}
        </button>
        <AccountMenu />
      </div>
    </header>
  )
}

function AccountMenu() {
  const { cuenta, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    function onDoc(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onDoc)
    return () => document.removeEventListener('mousedown', onDoc)
  }, [open])

  const initial = (cuenta?.nombre ?? 'B').trim().charAt(0).toUpperCase()

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-label="Cuenta"
        className="grid size-8 place-items-center rounded-full bg-accent text-[12px] font-bold text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
      >
        {initial}
      </button>
      {open && (
        <div className="glass reg absolute right-0 top-10 z-30 w-60 rounded-[10px] p-3 text-[12px] shadow-[var(--shadow-pop)]">
          <p className="font-semibold text-ink">{cuenta?.nombre ?? 'Invitado'}</p>
          <p className="mt-0.5 text-ink-3">{cuenta?.email}</p>
          <p className="mt-0.5 text-ink-3">
            {cuenta?.empresa_nombre} · {cuenta?.rol}
          </p>
          <button
            type="button"
            onClick={signOut}
            className="mt-3 w-full rounded-[7px] border border-hair-2 bg-panel-2 py-1.5 text-[12px] font-semibold text-ink-2 hover:text-ink"
          >
            Cerrar sesión
          </button>
        </div>
      )}
    </div>
  )
}

function UpdatedClock() {
  const [since] = useState(() => new Date().toISOString())
  const [, force] = useState(0)

  useEffect(() => {
    const id = setInterval(() => force((n) => n + 1), 5000)
    return () => clearInterval(id)
  }, [])

  return (
    <span className="hidden text-[11px] text-ink-3 sm:inline">
      Actualizado <b className="font-semibold text-ink-2">{ago(since)}</b>
    </span>
  )
}
