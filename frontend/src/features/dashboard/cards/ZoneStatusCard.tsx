/**
 * Purpose: Distribution of the predio's zones across the three states, as a
 *          donut plus a labelled legend (colour + shape + word + count).
 * Inputs:  ScadaGrid (or loading/error).
 * Outputs: Panel "02 · Estado de zonas".
 */
import { Link } from 'react-router-dom'

import { Donut } from '@/components/ui/Donut'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import type { Estado, ScadaGrid } from '@/lib/types'

const ORDER: { estado: Estado; label: string; glyph: string; color: string }[] = [
  { estado: 'optimo', label: 'Óptimo', glyph: '●', color: '#1c7a43' },
  { estado: 'atencion', label: 'Atención', glyph: '▲', color: '#a35c07' },
  { estado: 'critico', label: 'Crítico', glyph: '■', color: '#b02a1f' },
]

interface ZoneStatusCardProps {
  grid: ScadaGrid | undefined
  isLoading: boolean
  error: unknown
  className?: string
}

export function ZoneStatusCard({ grid, isLoading, error, className }: ZoneStatusCardProps) {
  const counts: Record<Estado, number> = { optimo: 0, atencion: 0, critico: 0 }
  for (const zona of grid?.zonas ?? []) counts[zona.estado.estado] += 1
  const total = (grid?.zonas ?? []).length

  return (
    <Panel
      index="02"
      title="Estado de zonas"
      className={className}
      action={
        <Link to="/scada" className="whitespace-nowrap text-[11px] font-semibold text-accent">
          Mapa SCADA →
        </Link>
      }
    >
      <QueryState isLoading={isLoading} error={error} isEmpty={total === 0}>
        <div className="flex items-center gap-4">
          <Donut
            segments={ORDER.map((o) => ({ key: o.estado, value: counts[o.estado], color: o.color }))}
            centerValue={String(total)}
            centerLabel="ZONAS"
          />
          <ul className="flex min-w-0 flex-col gap-2">
            {ORDER.map((o) => (
              <li key={o.estado} className="flex items-center gap-2 text-[12px] text-ink-2">
                <span className="size-2.5 shrink-0" style={{ background: o.color }} aria-hidden />
                <span className="w-3 text-center text-[11px]" aria-hidden>
                  {o.glyph}
                </span>
                {o.label}
                <b className="mono ml-auto font-bold text-ink">{counts[o.estado]}</b>
              </li>
            ))}
          </ul>
        </div>
      </QueryState>
    </Panel>
  )
}
