/**
 * Purpose: Detail panel for the zone selected on the SCADA map — its state,
 *          the readings behind that state, and the plain-language risk factors.
 * Inputs:  selected zone code (null shows a prompt).
 * Outputs: A glass panel.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { StatusChip } from '@/components/ui/StatusChip'
import { useZonaDetalle } from '@/hooks/useScada'
import { dateTime, num } from '@/lib/format'

interface ZoneDetailPanelProps {
  codigo: string | null
}

export function ZoneDetailPanel({ codigo }: ZoneDetailPanelProps) {
  const { data, isLoading, error } = useZonaDetalle(codigo)

  return (
    <Panel index="›" title={codigo ? `Zona ${codigo}` : 'Detalle de zona'}>
      {codigo == null ? (
        <p className="text-[12px] text-ink-3">Elegí una zona en el mapa para ver su detalle.</p>
      ) : (
        <QueryState isLoading={isLoading} error={error}>
          {data && (
            <div className="flex flex-col gap-3">
              <div className="flex items-center gap-2">
                <StatusChip estado={data.estado.estado} />
                <span className="mono text-[12px] text-ink-3">
                  score {num(data.estado.score_salud)}
                </span>
              </div>

              <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
                <Reading label="Humedad de suelo" value={fmt(data.humedad_suelo_pct, '%')} />
                <Reading label="Temperatura" value={fmt(data.temperatura_c, ' °C')} />
                <Reading label="NDVI" value={fmt(data.ndvi, '', 2)} />
                <Reading label="Dosis aplicada" value={fmt(data.dosis_aplicada_l_m2, ' L/m²', 1)} />
              </dl>

              <div>
                <p className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">Último riego</p>
                <p className="mono mt-1 text-[12px] text-ink-2">
                  {data.ultimo_riego ? dateTime(data.ultimo_riego) : 'sin registro'}
                </p>
              </div>

              {data.estado.factores_riesgo.length > 0 && (
                <div>
                  <p className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
                    Factores de riesgo
                  </p>
                  <ul className="mt-1.5 flex flex-col gap-1">
                    {data.estado.factores_riesgo.map((f) => (
                      <li key={f} className="flex gap-2 text-[12px] text-ink-2">
                        <span className="mt-px text-warn" aria-hidden>
                          ▲
                        </span>
                        {f}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </QueryState>
      )}
    </Panel>
  )
}

function Reading({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">{label}</dt>
      <dd className="mono mt-1 text-[15px] font-bold text-ink">{value}</dd>
    </div>
  )
}

function fmt(value: number | null, unit: string, digits = 0): string {
  return value == null ? '—' : `${num(value, digits)}${unit}`
}
