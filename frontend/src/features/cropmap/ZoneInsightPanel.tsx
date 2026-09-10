/**
 * Purpose: Side panel for the satellite view. The environment read of the zone
 *          the operator picked or drew -- crop-state indices (NDVI, NDWI) and
 *          weather (soil moisture, temperature, ET0, next-24h rain), each tagged
 *          with where it came from -- a 14-day NDVI sparkline, and the action to
 *          add the parcel to the SCADA.
 * Inputs:  the normalised insight (or null), register mutation state + handler.
 * Outputs: a glass panel.
 */
import { Panel } from '@/components/ui/Panel'
import { Button } from '@/components/ui/Button'
import { OriginTag } from '@/components/ui/OriginTag'
import type { CalidadTierra, Coordenada, FaseLunar, MetaOrigen } from '@/lib/types'
import type { FuenteOrigen } from '@/lib/origen'

export interface ZoneInsight {
  nombre: string
  poligono: Coordenada[]
  centro: Coordenada
  hectareas: number
  ndvi: number
  ndwi: number
  ndviSerie: number[]
  humedadSuelo: number
  temperatura: number
  et0: number
  lluvia24h: number
  faseLunar: FaseLunar
  calidadTierra: CalidadTierra
  origen: MetaOrigen
  origenClima: MetaOrigen
  sintetico: boolean
}

const CALIDAD_META: Record<CalidadTierra['nivel'], { label: string; cls: string }> = {
  buena: { label: 'Buena', cls: 'border-ok-line bg-ok-tint text-ok' },
  regular: { label: 'Regular', cls: 'border-warn-line bg-warn-tint text-warn' },
  pobre: { label: 'Pobre', cls: 'border-crit-line bg-crit-tint text-crit' },
}

const MARKER_CLASS: Record<FuenteOrigen, string> = {
  satelite: 'bg-accent',
  clima: 'bg-[#6f97bd]',
  sensor: 'bg-ok',
  externo: 'bg-ink-3',
  sintetico: 'bg-warn',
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
          Tocá una zona verde en el mapa, o dibujá una con el lápiz o el
          rectángulo, para ver su NDVI, humedad, ET₀ y calidad de tierra.
        </p>
      </Panel>
    )
  }

  const cal = CALIDAD_META[insight.calidadTierra.nivel]
  const cropSrc = insight.origen.fuente
  const climaSrc = insight.origenClima.fuente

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
      <div className="mb-3 flex flex-wrap items-center gap-1.5">
        <OriginTag origen={insight.origen} />
        {climaSrc !== cropSrc && <OriginTag origen={insight.origenClima} />}
      </div>

      <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
        <Metric label="NDVI" value={insight.ndvi.toFixed(2)} src={cropSrc} />
        <Metric label="NDWI · agua" value={insight.ndwi.toFixed(2)} src={cropSrc} />
        <Metric
          label="Humedad de suelo"
          value={`${insight.humedadSuelo.toFixed(0)} %`}
          src={climaSrc}
        />
        <Metric label="Temperatura" value={`${insight.temperatura.toFixed(0)} °C`} src={climaSrc} />
        <Metric label="ET₀ referencia" value={`${insight.et0.toFixed(1)} mm`} src={climaSrc} />
        <Metric label="Lluvia 24 h" value={`${insight.lluvia24h.toFixed(1)} mm`} src={climaSrc} />
        <Metric label="Superficie" value={`${insight.hectareas.toFixed(2)} ha`} />
        <Metric label="Índice de tierra" value={insight.calidadTierra.indice.toFixed(0)} />
      </dl>

      <Sparkline serie={insight.ndviSerie} src={cropSrc} />

      <div className="mt-3 flex flex-wrap gap-x-3.5 gap-y-1 text-[10.5px] text-ink-3">
        <LegendDot color="#1c7a43" label="Óptimo" />
        <LegendDot color="#a35c07" label="Atención" />
        <LegendDot color="#b02a1f" label="Crítico" />
        <LegendDot color="#2f5d86" label="Dibujada" />
      </div>

      <p className="mt-3 text-[11px] text-ink-3">
        {insight.calidadTierra.basis} Fase lunar {insight.faseLunar.fase.toLowerCase()} ·{' '}
        {insight.faseLunar.iluminacion_pct.toFixed(0)} % (dato informativo, no alimenta el
        modelo de riesgo).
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

function Metric({ label, value, src }: { label: string; value: string; src?: FuenteOrigen }) {
  return (
    <div className="animate-[rise_.34s_cubic-bezier(0.16,1,0.3,1)_both]">
      <dt className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.09em] text-ink-3">
        {src && <span className={`size-2 shrink-0 rounded-[2px] ${MARKER_CLASS[src]}`} />}
        {label}
      </dt>
      <dd className="mono mt-0.5 text-[15px] font-bold text-ink">{value}</dd>
    </div>
  )
}

function Sparkline({ serie, src }: { serie: number[]; src: FuenteOrigen }) {
  if (serie.length < 2) return null
  const min = Math.min(...serie)
  const max = Math.max(...serie)
  const span = max - min || 1
  const w = 240
  const h = 40
  const pts = serie.map((v, i) => {
    const x = (i / (serie.length - 1)) * w
    const y = h - ((v - min) / span) * (h - 6) - 3
    return [x, y] as const
  })
  const line = pts.map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`).join(' ')
  const delta = serie[serie.length - 1] - serie[0]

  return (
    <div className="mt-3.5 rounded-[7px] border border-hair bg-white/40 px-3 py-2.5">
      <div className="flex items-baseline justify-between text-[10px] uppercase tracking-[0.09em] text-ink-3">
        <span className="flex items-center gap-1.5">
          <span className={`size-2 rounded-[2px] ${MARKER_CLASS[src]}`} />
          NDVI · últimos 14 días
        </span>
        <b className={`mono text-[12px] ${delta >= 0 ? 'text-ok' : 'text-crit'}`}>
          {delta >= 0 ? '+' : '−'}
          {Math.abs(delta).toFixed(2)}
        </b>
      </div>
      <svg viewBox={`0 0 ${w} ${h}`} className="mt-1.5 block h-[40px] w-full" preserveAspectRatio="none">
        <path
          d={`${line} L${w},${h} L0,${h} Z`}
          fill="rgba(47,93,134,0.12)"
        />
        <path
          d={line}
          fill="none"
          stroke="var(--color-accent)"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{
            strokeDasharray: 400,
            strokeDashoffset: 400,
            animation: 'draw-line 1s cubic-bezier(0.16,1,0.3,1) .15s forwards',
          }}
        />
        <circle cx={pts[pts.length - 1][0]} cy={pts[pts.length - 1][1]} r={2.5} fill="var(--color-accent)" />
      </svg>
    </div>
  )
}

function LegendDot({ color, label }: { color: string; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <i className="size-[9px] rounded-[2px]" style={{ background: color }} />
      {label}
    </span>
  )
}
