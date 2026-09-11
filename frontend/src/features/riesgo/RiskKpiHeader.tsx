/**
 * Purpose: Horizontal KPI band for the Riesgos screen header — the economic
 *          and severity summary a supervisor reads first, before the detail
 *          below. Same pattern as SCADA's KpiStrip. The water-at-risk number
 *          is the protagonist (Parte E: it moved here from its own card).
 * Inputs:  RiesgoPredioKpis query result.
 * Outputs: A glass panel with 3 stats, the first count-up animated.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useCountUp } from '@/hooks/useCountUp'
import { num } from '@/lib/format'
import type { RiesgoPredioKpis } from '@/lib/types'

interface RiskKpiHeaderProps {
  kpis: RiesgoPredioKpis | undefined
  isLoading: boolean
  error: unknown
}

export function RiskKpiHeader({ kpis, isLoading, error }: RiskKpiHeaderProps) {
  const m3EnRiesgo = useCountUp((kpis?.litros_en_riesgo ?? 0) / 1000, { decimals: 1 })

  return (
    <Panel title="Riesgo hídrico del predio">
      <QueryState isLoading={isLoading} error={error}>
        {kpis && (
          <dl className="grid grid-cols-1 gap-x-6 gap-y-4 sm:grid-cols-3">
            <Stat
              label="Agua en riesgo de desperdicio"
              value={num(m3EnRiesgo, 1)}
              suffix="m³"
              big
            />
            <Stat
              label="Zonas en riesgo alto"
              value={String(kpis.zonas_riesgo_alto)}
              suffix="/ 24"
              accent={kpis.zonas_riesgo_alto > 0 ? '#b02a1f' : undefined}
            />
            <Stat
              label="Déficit total del predio"
              value={num(kpis.deficit_total_mm, 1)}
              suffix="mm"
            />
          </dl>
        )}
      </QueryState>
    </Panel>
  )
}

function Stat({
  label,
  value,
  suffix,
  accent,
  big = false,
}: {
  label: string
  value: string
  suffix?: string
  accent?: string
  big?: boolean
}) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className="mono mt-1 flex items-baseline gap-1.5">
        <span
          className={big ? 'text-[32px] font-bold leading-none' : 'text-[24px] font-bold leading-none'}
          style={accent ? { color: accent } : undefined}
        >
          {value}
        </span>
        {suffix && <span className="text-[11px] text-ink-3">{suffix}</span>}
      </dd>
    </div>
  )
}
