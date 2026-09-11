/**
 * Purpose: The screen's hero — one "ficha de riesgo" per zone, worst-first,
 *          replacing the old plan-vs-ejecutado / nivel-de-riesgo / cola-de-
 *          prioridad trio with a single composite row: priority position, a
 *          severity bar that folds deficit + execution deviation into one
 *          number, and compact chips for the two components. Clicking a row
 *          opens the detail drawer and sets it as the simulated zone. Below
 *          the list, the drought heatmap gives the spatial read the list
 *          alone can't.
 * Inputs:  RiesgoZonaRow[] (already sorted worst-first by the server), the
 *          chosen horizonte (for the heatmap's own fetch), the open zone.
 * Outputs: A wide glass panel: ranked list + heatmap.
 */
import { motion } from 'framer-motion'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import { num, signed } from '@/lib/format'
import type { Horizonte, RiesgoZonaRow } from '@/lib/types'
import { useMapaSequia } from '@/hooks/useRiesgo'

import { DroughtHeatmap } from './DroughtHeatmap'

const ESTADO_DOT: Record<RiesgoZonaRow['estado_actual'], string> = {
  optimo: '#1c7a43',
  atencion: '#a35c07',
  critico: '#b02a1f',
}

function severityColor(s: number): string {
  if (s >= 0.6) return '#b02a1f'
  if (s >= 0.3) return '#a35c07'
  return '#1c7a43'
}

interface UnifiedRiskBoardProps {
  rows: RiesgoZonaRow[]
  isLoading: boolean
  error: unknown
  horizonte: Horizonte
  selected: string | null
  onSelect: (codigo: string) => void
}

export function UnifiedRiskBoard({
  rows,
  isLoading,
  error,
  horizonte,
  selected,
  onSelect,
}: UnifiedRiskBoardProps) {
  const heatmap = useMapaSequia(horizonte)

  return (
    <Panel
      title="Tablero de riesgo por zona"
      className="shadow-[var(--shadow-pop)]"
      action={
        <span className="mono text-[11px] text-ink-3">
          {rows.length} zona{rows.length === 1 ? '' : 's'} · peor primero
        </span>
      }
    >
      <QueryState isLoading={isLoading} error={error} isEmpty={rows.length === 0}>
        <ul className="flex flex-col">
          {rows.map((r) => {
            const isSelected = r.zona_codigo === selected
            const color = severityColor(r.severidad)
            return (
              <motion.li key={r.zona_codigo} layout transition={{ duration: 0.28, ease: [0.22, 0.61, 0.36, 1] }}>
                <button
                  type="button"
                  onClick={() => onSelect(r.zona_codigo)}
                  aria-pressed={isSelected}
                  className={cn(
                    'flex w-full items-center gap-3 border-t border-hair px-1 py-2.5 text-left first:border-t-0',
                    'transition-[transform,background-color] duration-150 ease-[var(--ease)] hover:scale-[1.005] hover:bg-[rgba(238,242,245,0.6)]',
                    isSelected && 'bg-accent-soft',
                  )}
                >
                  <span className="mono w-6 shrink-0 text-[11px] text-ink-3">
                    {r.prioridad}
                  </span>
                  <span
                    aria-hidden
                    className="h-1.5 w-1.5 shrink-0 rounded-full"
                    style={{ background: ESTADO_DOT[r.estado_actual] }}
                  />
                  <span className="mono w-9 shrink-0 text-[12.5px] font-bold text-ink">
                    {r.zona_codigo}
                  </span>

                  <div className="min-w-0 flex-1">
                    <div className="h-2 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
                      <motion.div
                        className="h-full rounded-[2px]"
                        style={{ background: color }}
                        initial={false}
                        animate={{ width: `${Math.round(r.severidad * 100)}%` }}
                        transition={{ duration: 0.4, ease: [0.22, 0.61, 0.36, 1] }}
                      />
                    </div>
                  </div>

                  <span className="mono hidden shrink-0 flex-col items-end text-[10.5px] leading-tight text-ink-3 sm:flex">
                    <span>déficit {num(r.deficit_pct * 100)}%</span>
                    <span>
                      ejec. {signed(r.desvio_plan_ejecutado_pct * 100, 0)}%
                    </span>
                  </span>

                  <span
                    className="mono w-12 shrink-0 text-right text-[13px] font-bold"
                    style={{ color }}
                  >
                    {num(r.severidad * 100)}%
                  </span>
                </button>
              </motion.li>
            )
          })}
        </ul>

        <div className="mt-4 border-t border-hair pt-4">
          <div className="mb-2 flex items-baseline justify-between">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
              Mapa de calor de sequía
            </h4>
            <span className="text-[11px] text-ink-3">
              intensidad del déficit hídrico proyectado
            </span>
          </div>
          <QueryState isLoading={heatmap.isLoading} error={heatmap.error}>
            <DroughtHeatmap
              celdas={heatmap.data ?? []}
              selected={selected}
              onSelect={onSelect}
            />
          </QueryState>
        </div>
      </QueryState>
    </Panel>
  )
}
