/**
 * Purpose: Side panel for the crop map. Shows the environment read of the zone
 *          the operator picked (a candidate green zone or one they drew) and the
 *          action to add it to SCADA and focus monitoring there.
 * Inputs:  the normalised insight (or null), register mutation state + handler.
 * Outputs: A glass panel.
 */
import { Panel } from '@/components/ui/Panel'
import { Button } from '@/components/ui/Button'
import { OriginTag } from '@/components/ui/OriginTag'
import type { CalidadTierra, Coordenada, FaseLunar, MetaOrigen } from '@/lib/types'

export interface ZoneInsight {
  nombre: string
  poligono: Coordenada[]
  centro: Coordenada
  hectareas: number
  ndvi: number
  humedad_suelo_pct: number
  temperatura_c: number
  calidad_tierra: CalidadTierra
  fase_lunar: FaseLunar
  origen: MetaOrigen
  sintetico: boolean
}

const CALIDAD_META: Record<CalidadTierra['nivel'], { label: string; cls: string }> = {
  buena: { label: 'Buena', cls: 'border-ok-line bg-ok-tint text-ok' },
  regular: { label: 'Regular', cls: 'border-warn-line bg-warn-tint text-warn' },
  pobre: { label: 'Pobre', cls: 'border-crit-line bg-crit-tint text-crit' },
}

interface Props {
  insight: ZoneInsight | null
  onRegister: () => void
  registering: boolean
  registeredCodigo: string | null
  error: string | null
}

export function ZoneInsightPanel({
  insight,
  onRegister,
  registering,
  registeredCodigo,
  error,
}: Props) {
  if (!insight) {
    return (
      <Panel index="02" title="Zona seleccionada">
        <p className="text-[12px] text-ink-3">
          Tocá una zona verde en el mapa, o dibujá uná con el cursor, para ver su
          NDVI, humedad y calidad de tierra.
        </p>
      </Panel>
    )
  }

  const cal = CALIDAD_META[insight.calidad_tierra.nivel]

  return (
    <Panel
      index="02"
      title={insight.nombre}
      action={
        <span className={`mono rounded-full border px-2 py-0.5 text-[10.5px] font-semibold ${cal.cls}`}>
          Tierra {cal.label}
        </span>
      }
    >
      <div className="mb-3">
        <OriginTag origen={insight.origen} />
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
        <Metric label="NDVI" value={insight.ndvi.toFixed(2)} />
        <Metric label="Humedad de suelo" value={`${insight.humedad_suelo_pct.toFixed(0)} %`} />
        <Metric label="Temperatura" value={`${insight.temperatura_c.toFixed(0)} °C`} />
        <Metric label="Superficie" value={`${insight.hectareas.toFixed(2)} ha`} />
        <Metric
          label="Fase lunar"
          value={`${insight.fase_lunar.fase} · ${insight.fase_lunar.iluminacion_pct.toFixed(0)} %`}
        />
        <Metric
          label="Índice de tierra"
          value={insight.calidad_tierra.indice.toFixed(0)}
        />
      </dl>

      <p className="mt-3 text-[11px] text-ink-3">
        {insight.calidad_tierra.basis}
        {insight.sintetico && ' Estimación sintética hasta conectar el proveedor satelital.'}
      </p>

      <p className="mono mt-2 text-[11px] text-ink-4">
        {insight.centro.lat.toFixed(4)}, {insight.centro.lon.toFixed(4)}
      </p>

      {registeredCodigo ? (
        <p className="mt-3 rounded-[7px] border border-ok-line bg-ok-tint px-2.5 py-2 text-[12px] text-ok">
          Zona <b>{registeredCodigo}</b> agregada al SCADA. El monitoreo ahora la
          incluye.
        </p>
      ) : (
        <>
          {error && (
            <p className="mt-3 rounded-[7px] border border-crit-line bg-crit-tint px-2.5 py-2 text-[12px] text-crit">
              {error}
            </p>
          )}
          <Button
            variant="primary"
            className="mt-3 w-full py-2"
            onClick={onRegister}
            disabled={registering}
          >
            {registering ? 'Agregando…' : 'Agregar al SCADA y enfocar monitoreo'}
          </Button>
        </>
      )}
    </Panel>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[10.5px] uppercase tracking-[0.09em] text-ink-3">{label}</dt>
      <dd className="mono mt-0.5 text-[15px] font-bold text-ink">{value}</dd>
    </div>
  )
}
