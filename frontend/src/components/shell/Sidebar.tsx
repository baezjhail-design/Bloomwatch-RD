/**
 * Purpose: Left navigation rail. Glass surface over the blueprint grid, with the
 *          brand mark, grouped screen links, and a live "connected to the
 *          irrigation system" status plug at the foot.
 * Inputs:  Current route (via <NavLink>); NAV_GROUPS from app/nav.
 * Outputs: The <aside> navigation element.
 */
import { NavLink } from 'react-router-dom'

import { NAV_GROUPS } from '@/app/nav'
import { isDemoData, useProviders } from '@/hooks/useProviders'
import { cn } from '@/lib/cn'

export function Sidebar() {
  return (
    <aside className="glass z-20 flex h-full min-h-0 flex-col gap-1 overflow-y-auto border-y-0 border-l-0 px-3 py-4">
      <BrandMark />

      <nav className="mt-1 flex flex-col gap-0.5">
        {NAV_GROUPS.map((group, index) => (
          <div key={group.heading ?? 'root'} className={cn(index > 0 && 'mt-2')}>
            {group.heading && (
              <p className="px-2 pb-1.5 pt-3 text-[11px] font-bold uppercase tracking-[0.14em] text-ink-3">
                {group.heading}
              </p>
            )}
            {group.items.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === '/'}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-2.5 rounded-[7px] px-2 py-[7px] text-[12.5px] text-ink-2 transition-colors',
                    'hover:bg-[rgba(238,242,245,0.7)] hover:text-ink',
                    isActive &&
                      'bg-accent-soft font-semibold text-accent hover:bg-accent-soft hover:text-accent',
                  )
                }
              >
                <item.icon className="size-[15px] shrink-0 opacity-70" strokeWidth={2} />
                {item.label}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>

      <div className="flex-1" />
      <ConnectionPlug />
    </aside>
  )
}

function BrandMark() {
  return (
    <div className="flex items-center gap-2.5 border-b border-hair px-1.5 pb-4 pt-0.5">
      <div className="grid size-[30px] shrink-0 place-items-center border-[1.5px] border-accent text-accent">
        <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth={2}>
          <path d="M12 2v20M2 12h20M5 5l14 14M19 5L5 19" />
        </svg>
      </div>
      <div className="leading-tight">
        <div className="text-[12.5px] font-bold tracking-[0.04em]">BLOOM WATCH RD</div>
        <div className="mt-0.5 text-[11px] uppercase tracking-[0.13em] text-ink-3">
          Módulo de visibilidad
        </div>
      </div>
    </div>
  )
}

const PROVIDER_LABEL: Record<string, string> = {
  DemoRemoteProvider: 'satélite (demo)',
  CopernicusProvider: 'Sentinel-2',
  SentinelHubProvider: 'Sentinel Hub',
  MockOperationalProvider: 'riego (demo)',
  HttpOperationalProvider: 'sistema de riego',
}

function ConnectionPlug() {
  const { data } = useProviders()
  const demo = isDemoData(data)
  const fuente = data
    ? `${PROVIDER_LABEL[data.remote] ?? data.remote} + ${
        PROVIDER_LABEL[data.operational] ?? data.operational
      }`
    : '…'

  return (
    <div className="mx-1.5 mb-0.5 mt-2.5 rounded-[7px] border border-hair-2 bg-[rgba(238,242,245,0.7)] px-3 py-2.5">
      <div className="flex items-center gap-2 text-[11.5px] font-semibold text-ink-2">
        <SignalBars active={!demo} />
        {demo ? 'Modo demostración' : 'Conectado — sistema de riego'}
      </div>
      <p className="mt-1.5 text-[11px] text-ink-3">Fuente: {fuente}</p>
    </div>
  )
}

function SignalBars({ active }: { active: boolean }) {
  return (
    <span className="inline-flex h-[11px] items-end gap-[2px]" aria-hidden>
      {[35, 60, 85, 100].map((h, i) => (
        <span
          key={h}
          className={cn(
            'w-[3px]',
            active
              ? 'animate-[sigpulse_1.8s_ease-in-out_infinite] bg-ok'
              : 'bg-ink-4',
          )}
          style={{ height: `${h}%`, animationDelay: `${i * 0.2}s` }}
        />
      ))}
    </span>
  )
}
