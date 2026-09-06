/**
 * Purpose: Most recent operator-facing alerts, newest first, unacknowledged
 *          before acknowledged. Severity is carried by a mono tag with the word,
 *          not colour alone.
 * Inputs:  Alerta[] (or loading/error).
 * Outputs: Panel "08 · Alertas recientes".
 */
import { Link } from 'react-router-dom'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { ago } from '@/lib/format'
import { type Alerta, codigoFromZonaId } from '@/lib/types'

const MAX_ROWS = 6

interface AlertsCardProps {
  alertas: Alerta[] | undefined
  isLoading: boolean
  error: unknown
  className?: string
}

export function AlertsCard({ alertas, isLoading, error, className }: AlertsCardProps) {
  const rows = [...(alertas ?? [])]
    .sort((a, b) => {
      if (a.reconocida !== b.reconocida) return a.reconocida ? 1 : -1
      return b.timestamp.localeCompare(a.timestamp)
    })
    .slice(0, MAX_ROWS)

  return (
    <Panel
      index="08"
      title="Alertas recientes"
      className={className}
      action={
        <Link to="/scada" className="whitespace-nowrap text-[11px] font-semibold text-accent">
          Ver todas →
        </Link>
      }
    >
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={rows.length === 0}
        emptyLabel="Sin alertas activas. Todas las zonas dentro de rango."
      >
        <ul className="flex flex-col">
          {rows.map((a) => (
            <li
              key={a.id}
              className="flex items-center gap-2.5 border-t border-hair py-2 first:border-t-0"
            >
              <span
                className={`mono shrink-0 rounded-[3px] px-1.5 py-0.5 text-[11px] font-bold tracking-[0.04em] ${
                  a.severidad === 'critico'
                    ? 'bg-crit-tint text-crit'
                    : 'bg-warn-tint text-warn'
                }`}
              >
                {a.severidad === 'critico' ? 'CRÍT' : 'ATEN'} · {codigoFromZonaId(a.zona_id)}
              </span>
              <span className="min-w-0 flex-1 truncate text-[12px] text-ink-2">{a.mensaje}</span>
              <span className="shrink-0 text-[11px] text-ink-3">{ago(a.timestamp)}</span>
            </li>
          ))}
        </ul>
      </QueryState>
    </Panel>
  )
}
