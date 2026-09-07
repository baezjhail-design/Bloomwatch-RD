/**
 * Purpose: How much of the monitored area has a live field sensor reading versus
 *          satellite-only estimation — a trust signal for the rest of the board.
 * Inputs:  ScadaGrid (per-zone resumen) + PredioKpis (monitored hectares).
 * Outputs: Panel "03 · Cobertura".
 */
import { RadialGauge } from '@/components/ui/RadialGauge'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { num } from '@/lib/format'
import type { PredioKpis, ScadaGrid } from '@/lib/types'

interface CoverageCardProps {
  grid: ScadaGrid | undefined
  kpis: PredioKpis | undefined
  isLoading: boolean
  error: unknown
  className?: string
}

export function CoverageCard({ grid, kpis, isLoading, error, className }: CoverageCardProps) {
  const zonas = grid?.zonas ?? []
  const withSensor = zonas.filter((z) => z.resumen.humedad_suelo_pct != null).length
  const totalZonas = zonas.length
  const pct = totalZonas ? (withSensor / totalZonas) * 100 : 0
  const haTotal = kpis?.superficie_monitoreada_ha ?? 0
  const haWithSensor = totalZonas ? (withSensor / totalZonas) * haTotal : 0

  return (
    <Panel index="03" title="Cobertura" className={className}>
      <QueryState isLoading={isLoading} error={error} isEmpty={totalZonas === 0}>
        <div className="flex items-center gap-4">
          <RadialGauge value={pct} />
          <div className="min-w-0">
            <div className="mono text-[22px] font-bold leading-none">
              {withSensor}
              <span className="ml-1 align-super text-[11px] font-medium text-ink-3">
                / {totalZonas} zonas
              </span>
            </div>
            <p className="mt-1.5 text-[11.5px] text-ink-3">
              {withSensor === totalZonas
                ? `Cobertura total: ${num(haTotal, 0)} ha con sensor de campo activo.`
                : `${num(haWithSensor, 0)} de ${num(haTotal, 0)} ha con sensor; el resto se estima por satélite.`}
            </p>
          </div>
        </div>
      </QueryState>
    </Panel>
  )
}
