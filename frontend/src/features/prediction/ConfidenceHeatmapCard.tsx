/**
 * Purpose: Model confidence per zone as a continuous intensity gradient, not
 *          the solid status blocks used on the SCADA map — so it reads clearly
 *          as "how sure is the model here", never as zone health.
 * Inputs:  RankingRiesgoRow[], the selected code, an onSelect callback.
 * Outputs: A glass panel with one gradient track per zone.
 */
import { Panel } from '@/components/ui/Panel'
import { cn } from '@/lib/cn'
import { num } from '@/lib/format'
import type { RankingRiesgoRow } from '@/lib/types'

interface ConfidenceHeatmapCardProps {
  rows: RankingRiesgoRow[]
  selected: string | null
  onSelect: (codigo: string) => void
}

export function ConfidenceHeatmapCard({
  rows,
  selected,
  onSelect,
}: ConfidenceHeatmapCardProps) {
  const ordenadas = [...rows].sort((a, b) => a.zona_codigo.localeCompare(b.zona_codigo))

  return (
    <Panel title="Confianza del modelo por zona">
      <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 sm:grid-cols-3 lg:grid-cols-4">
        {ordenadas.map((r) => (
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
            <span className="relative h-3 flex-1 overflow-hidden rounded-[3px] border border-hair-2">
              <span
                className="absolute inset-0"
                style={{
                  background:
                    'linear-gradient(90deg, var(--panel-2), var(--accent))',
                  clipPath: `inset(0 ${100 - r.confianza * 100}% 0 0)`,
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
        Intensidad = confianza de la proyección, no estado de la zona.
      </p>
    </Panel>
  )
}
