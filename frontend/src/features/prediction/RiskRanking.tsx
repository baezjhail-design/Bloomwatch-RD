/**
 * Purpose: Zones ranked by their probability of entering a critical state within
 *          48 h, worst first. Clicking a row drives the moisture-forecast chart.
 * Inputs:  RankingRiesgoRow[], the selected code, an onSelect callback.
 * Outputs: A glass panel with the ranked list.
 */
import { Panel } from '@/components/ui/Panel'
import { StatusChip } from '@/components/ui/StatusChip'
import { cn } from '@/lib/cn'
import { num, pct } from '@/lib/format'
import type { RankingRiesgoRow } from '@/lib/types'

interface RiskRankingProps {
  rows: RankingRiesgoRow[]
  selected: string | null
  onSelect: (codigo: string) => void
}

function riskColor(p: number): string {
  if (p >= 0.6) return '#b02a1f'
  if (p >= 0.3) return '#a35c07'
  return '#1c7a43'
}

export function RiskRanking({ rows, selected, onSelect }: RiskRankingProps) {
  const conf = rows[0]?.confianza
  return (
    <Panel
      index="02"
      title="Riesgo de estado crítico · 48 h"
      action={
        conf != null && (
          <span className="mono whitespace-nowrap text-[11px] text-ink-3">
            confianza del modelo {num(conf * 100)}%
          </span>
        )
      }
    >
      <ul className="flex max-h-[520px] flex-col overflow-y-auto">
        {rows.map((r, i) => (
          <li key={r.zona_codigo}>
            <button
              type="button"
              onClick={() => onSelect(r.zona_codigo)}
              aria-pressed={r.zona_codigo === selected}
              className={cn(
                'flex w-full items-center gap-2.5 border-t border-hair px-1 py-2 text-left transition-colors first:border-t-0 hover:bg-[rgba(238,242,245,0.6)]',
                r.zona_codigo === selected && 'bg-accent-soft',
              )}
            >
              <span className="mono w-5 shrink-0 text-[11px] text-ink-3">{i + 1}</span>
              <span className="mono w-8 shrink-0 text-[12px] font-bold text-ink">
                {r.zona_codigo}
              </span>
              <StatusChip estado={r.estado_actual} size="sm" />
              <div className="min-w-0 flex-1">
                <div className="h-2 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                  <div
                    className="h-full rounded-[2px]"
                    style={{ width: `${Math.round(r.probabilidad * 100)}%`, background: riskColor(r.probabilidad) }}
                  />
                </div>
              </div>
              <span
                className="mono w-12 shrink-0 text-right text-[12px] font-bold"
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
