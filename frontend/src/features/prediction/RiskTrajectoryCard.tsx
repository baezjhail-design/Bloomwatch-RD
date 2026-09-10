/**
 * Purpose: Zones ranked by their 48 h probability of turning critical, worst
 *          first. Selecting a row drives every other card on the screen.
 * Inputs:  RankingRiesgoRow[], the selected code, an onSelect callback.
 * Outputs: A glass panel with the ranked list.
 */
import { Panel } from '@/components/ui/Panel'
import { StatusChip } from '@/components/ui/StatusChip'
import { cn } from '@/lib/cn'
import { pct } from '@/lib/format'
import type { RankingRiesgoRow } from '@/lib/types'

function riskColor(p: number): string {
  if (p >= 0.6) return 'var(--crit)'
  if (p >= 0.3) return 'var(--warn)'
  return 'var(--ok)'
}

interface RiskTrajectoryCardProps {
  rows: RankingRiesgoRow[]
  selected: string | null
  onSelect: (codigo: string) => void
}

export function RiskTrajectoryCard({ rows, selected, onSelect }: RiskTrajectoryCardProps) {
  return (
    <Panel title="Trayectoria de riesgo · 48 h">
      <ul className="flex max-h-[360px] flex-col overflow-y-auto">
        {rows.map((r, i) => (
          <li key={r.zona_codigo}>
            <button
              type="button"
              onClick={() => onSelect(r.zona_codigo)}
              aria-pressed={r.zona_codigo === selected}
              className={cn(
                'flex w-full items-center gap-2.5 border-t border-hair px-1 py-2 text-left first:border-t-0',
                'transition-[background-color,transform] duration-150 ease-[var(--ease)] hover:scale-[1.01] hover:bg-[rgba(238,242,245,0.6)]',
                r.zona_codigo === selected && 'bg-accent-soft',
              )}
            >
              <span className="mono w-4 shrink-0 text-[11px] text-ink-3">{i + 1}</span>
              <span className="mono w-7 shrink-0 text-[12px] font-bold text-ink">
                {r.zona_codigo}
              </span>
              <StatusChip estado={r.estado_actual} size="sm" />
              <span className="h-2 flex-1 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                <span
                  className="block h-full rounded-[2px]"
                  style={{
                    width: `${Math.round(r.probabilidad * 100)}%`,
                    background: riskColor(r.probabilidad),
                  }}
                />
              </span>
              <span
                className="mono w-11 shrink-0 text-right text-[12px] font-bold"
                style={{ color: riskColor(r.probabilidad) }}
              >
                {pct(r.probabilidad * 100)}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </Panel>
  )
}
