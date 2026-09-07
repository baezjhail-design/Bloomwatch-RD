/**
 * Purpose: Dashboard hero — overall predio health score (0-100) with its status
 *          reading and a plain-language note on what the composite weighs.
 * Inputs:  PredioKpis (or loading/error).
 * Outputs: Panel "01 · Salud general del predio".
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { type Estado, StatusChip } from '@/components/ui/StatusChip'
import { num } from '@/lib/format'
import type { PredioKpis } from '@/lib/types'

function estadoFromScore(score: number): Estado {
  if (score >= 70) return 'optimo'
  if (score >= 45) return 'atencion'
  return 'critico'
}

interface HealthHeroCardProps {
  kpis: PredioKpis | undefined
  isLoading: boolean
  error: unknown
  className?: string
}

export function HealthHeroCard({ kpis, isLoading, error, className }: HealthHeroCardProps) {
  return (
    <Panel index="01" title="Salud general del predio" className={className}>
      <QueryState isLoading={isLoading} error={error}>
        {kpis && (
          <div className="flex h-full flex-col">
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
              <span className="mono text-[44px] font-bold leading-none tracking-[-0.02em]">
                {num(kpis.salud_general)}
              </span>
              <span className="mono text-[15px] text-ink-3">/ 100</span>
              <StatusChip estado={estadoFromScore(kpis.salud_general)} />
            </div>
            <p className="mt-3 max-w-prose text-[12.5px] text-ink-3">
              Índice compuesto: NDVI, humedad frente al rango óptimo del cultivo,
              estrés térmico y días sin riego. Ponderado por el perfil del cultivo.
            </p>

            <div className="mt-4 h-2 overflow-hidden rounded-[4px] border border-hair-2 bg-panel-2">
              <div
                className="h-full rounded-[3px] bg-accent transition-[width] duration-700"
                style={{ width: `${Math.max(0, Math.min(100, kpis.salud_general))}%` }}
              />
            </div>

            <dl className="mt-5 grid grid-cols-3 gap-3 border-t border-hair pt-4 text-ink-2">
              <Stat label="Superficie monitoreada" value={`${num(kpis.superficie_monitoreada_ha, 1)} ha`} />
              <Stat label="Zonas en alerta" value={`${kpis.zonas_en_alerta} / ${kpis.zonas_total}`} />
              <Stat
                label="Humedad promedio"
                value={
                  kpis.humedad_promedio_pct == null
                    ? '—'
                    : `${num(kpis.humedad_promedio_pct)} %`
                }
              />
            </dl>
          </div>
        )}
      </QueryState>
    </Panel>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className="mono mt-1 text-[16px] font-bold text-ink">{value}</dd>
    </div>
  )
}
