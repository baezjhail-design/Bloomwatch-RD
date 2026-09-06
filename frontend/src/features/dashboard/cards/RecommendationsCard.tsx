/**
 * Purpose: Count of recommendations awaiting a professional's decision, with the
 *          few most confident ones previewed. This card only displays — the
 *          approve/discard workflow lives on the Recomendaciones IA screen.
 * Inputs:  Recomendacion[] (or loading/error).
 * Outputs: Panel "09 · Recomendaciones".
 */
import { Link } from 'react-router-dom'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { pct } from '@/lib/format'
import { codigoFromZonaId, type Recomendacion } from '@/lib/types'

const MAX_ROWS = 3

interface RecommendationsCardProps {
  recomendaciones: Recomendacion[] | undefined
  isLoading: boolean
  error: unknown
  className?: string
}

export function RecommendationsCard({
  recomendaciones,
  isLoading,
  error,
  className,
}: RecommendationsCardProps) {
  const pending = (recomendaciones ?? []).filter((r) => !r.aprobada)
  const preview = [...pending].sort((a, b) => b.confianza - a.confianza).slice(0, MAX_ROWS)

  return (
    <Panel
      index="09"
      title="Recomendaciones"
      className={className}
      action={
        <Link
          to="/recomendaciones"
          className="whitespace-nowrap text-[11px] font-semibold text-accent"
        >
          Recomendaciones IA →
        </Link>
      }
    >
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={pending.length === 0}
        emptyLabel="Sin recomendaciones pendientes de aprobación."
      >
        <div className="flex items-baseline gap-2">
          <span className="mono text-[22px] font-bold leading-none">{pending.length}</span>
          <span className="text-[12px] text-ink-3">pendientes de aprobación humana</span>
        </div>

        <ul className="mt-3 grid gap-2 sm:grid-cols-3">
          {preview.map((r) => (
            <li key={r.id} className="rounded-[7px] border border-hair bg-panel-2 px-3 py-2">
              <div className="mono text-[11.5px] font-bold text-ink">
                {codigoFromZonaId(r.zona_id)}
                <span className="ml-1.5 font-medium text-ink-3">
                  confianza {pct(r.confianza * 100)}
                </span>
              </div>
              <p className="mt-1 line-clamp-2 text-[12px] text-ink-2">{r.accion}</p>
            </li>
          ))}
        </ul>

        <p className="mt-3 border-t border-hair pt-2.5 text-[11px] text-ink-3">
          La decisión final y su ejecución las toma el profesional a cargo.
        </p>
      </QueryState>
    </Panel>
  )
}
