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
import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'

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
        <div className="grid size-8 place-items-center rounded-full bg-accent text-[12px] font-bold text-white">
          J
        </div>
      </div>
    </header>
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
