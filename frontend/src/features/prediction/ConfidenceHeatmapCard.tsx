/**
 * Purpose: Model confidence per zone as a continuous intensity gradient, not
 *          the solid status blocks used on the SCADA map — so it reads clearly
 *          as "how sure is the projection here", never as zone health. The
 *          figure is each zone's 7-day projection confidence.
 * Inputs:  the selected zone code + an onSelect callback.
 * Outputs: A glass panel with one gradient track per zone.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useConfianzaProyeccion } from '@/hooks/usePrediccion'
import { cn } from '@/lib/cn'
import { num } from '@/lib/format'

interface ConfidenceHeatmapCardProps {
  selected: string | null
  onSelect: (codigo: string) => void
}

export function ConfidenceHeatmapCard({ selected, onSelect }: ConfidenceHeatmapCardProps) {
  const q = useConfianzaProyeccion()
  const rows = [...(q.data ?? [])].sort((a, b) =>
    a.zona_codigo.localeCompare(b.zona_codigo),
  )

  return (
    <Panel title="Confianza de la proyección por zona">
      <QueryState isLoading={q.isLoading} error={q.error} isEmpty={rows.length === 0}>
        <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 sm:grid-cols-3 lg:grid-cols-4">
          {rows.map((r) => (
            <button
              key={r.zona_codigo}
              type="button"
              onClick={() => onSelect(r.zona_codigo)}
              aria-pressed={r.zona_codigo === selected}
              className={cn(
                'flex items-center gap-2 rounded-[6px] px-1.5 py-1 text-left',
                'transition-transform duration-150 ease-[var(--ease)] hover:scale-[1.01]',
                r.zona_codigo === selected && 'bg-accent-soft',
              )}
            >
              <span className="mono w-7 shrink-0 text-[11px] font-bold text-ink">
                {r.zona_codigo}
              </span>
              <span className="relative h-3 flex-1 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                <span
                  className="absolute inset-y-0 left-0"
                  style={{
                    width: `${Math.round(r.confianza * 100)}%`,
                    background: 'linear-gradient(90deg, #cfe0ef, var(--accent))',
                  }}
                />
              </span>
              <span className="mono w-9 shrink-0 text-right text-[11px] text-ink-3">
                {num(r.confianza * 100)}%
              </span>
            </button>
          ))}
        </div>
        <p className="mt-2 text-[11px] text-ink-3">
          Intensidad = confianza del modelo a 7 días, no estado de la zona.
        </p>
      </QueryState>
    </Panel>
  )
}
