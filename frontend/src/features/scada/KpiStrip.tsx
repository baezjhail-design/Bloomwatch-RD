/**
 * Purpose: Horizontal KPI band for the SCADA screen header — the aggregate
 *          numbers a supervisor reads first.
 * Inputs:  PredioKpis query result.
 * Outputs: A glass panel with 4 stats.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { estadoFromScore, ESTADO_META } from '@/lib/estado'
import { num } from '@/lib/format'
import type { PredioKpis } from '@/lib/types'

interface KpiStripProps {
  kpis: PredioKpis | undefined
  predioNombre?: string
  isLoading: boolean
  error: unknown
}

export function KpiStrip({ kpis, predioNombre, isLoading, error }: KpiStripProps) {
  return (
    <Panel index="00" title={`Predio · ${predioNombre ?? 'sin nombre'}`}>
      <QueryState isLoading={isLoading} error={error}>
        {kpis && (
          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
            <Stat
              label="Salud general"
              value={num(kpis.salud_general)}
              suffix="/ 100"
              accent={ESTADO_META[estadoFromScore(kpis.salud_general)].color}
            />
            <Stat
              label="Zonas en alerta"
              value={String(kpis.zonas_en_alerta)}
              suffix={`/ ${kpis.zonas_total}`}
            />
            <Stat
              label="Superficie monitoreada"
              value={num(kpis.superficie_monitoreada_ha, 1)}
              suffix="ha"
            />
            <Stat
              label="Humedad promedio"
              value={kpis.humedad_promedio_pct == null ? '—' : num(kpis.humedad_promedio_pct)}
              suffix={kpis.humedad_promedio_pct == null ? '' : '%'}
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
}: {
  label: string
  value: string
  suffix?: string
  accent?: string
}) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className="mono mt-1 flex items-baseline gap-1.5">
        <span className="text-[24px] font-bold leading-none" style={accent ? { color: accent } : undefined}>
          {value}
        </span>
        {suffix && <span className="text-[11px] text-ink-3">{suffix}</span>}
      </dd>
    </div>
  )
}
