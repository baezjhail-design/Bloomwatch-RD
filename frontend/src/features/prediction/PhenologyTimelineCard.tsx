/**
 * Purpose: The crop cycle as a horizontal timeline — Trasplante → Hoy →
 *          Floración → Maduración → Cosecha, each future stage carrying its day
 *          range, with "Hoy" marked by a pulsing dot. GDD figures sit below as
 *          supporting text, not the headline.
 * Inputs:  the zone code.
 * Outputs: A glass panel with an SVG timeline.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useFenologiaZona } from '@/hooks/usePrediccion'
import { dateShort } from '@/lib/format'
import type { HitoFenologico } from '@/lib/types'

const LABEL: Record<HitoFenologico['nombre'], string> = {
  trasplante: 'Trasplante',
  floracion: 'Floración',
  maduracion: 'Maduración',
  cosecha: 'Cosecha',
}

interface PhenologyTimelineCardProps {
  codigo: string
}

export function PhenologyTimelineCard({ codigo }: PhenologyTimelineCardProps) {
  const q = useFenologiaZona(codigo)
  const data = q.data

  const hitos = data?.hitos ?? []
  const hoy = data?.dia_actual ?? 0
  const span = Math.max(hoy + 1, ...hitos.map((h) => h.dia_max), 1)
  const x = (dia: number) => `${Math.min(100, Math.max(0, (dia / span) * 100))}%`

  return (
    <Panel title={`Ciclo del cultivo · Zona ${codigo}`}>
      <QueryState isLoading={q.isLoading} error={q.error} isEmpty={hitos.length === 0}>
        <div className="relative mt-2 h-[112px]">
          {/* baseline */}
          <div className="absolute left-0 right-0 top-9 h-px bg-hair-2" />
          {/* elapsed portion */}
          <div
            className="absolute top-9 h-px bg-accent"
            style={{ left: 0, width: x(hoy) }}
          />

          {hitos.map((h) => {
            const future = !h.alcanzado
            return (
              <div
                key={h.nombre}
                className="absolute -translate-x-1/2 text-center"
                style={{ left: x(h.dia_estimado), top: 0, width: 96 }}
              >
                <div className="mono text-[10px] font-semibold uppercase tracking-wide text-ink-3">
                  {LABEL[h.nombre]}
                </div>
                <div className="mono mt-0.5 text-[10px] text-ink-3">
                  {future ? `día ${h.dia_min}–${h.dia_max}` : dateShort(h.fecha_estimada)}
                </div>
                <div
                  className="mx-auto mt-1 h-2.5 w-2.5 rounded-full border"
                  style={{
                    marginTop: 12,
                    background: future ? 'var(--panel-solid)' : 'var(--accent)',
                    borderColor: 'var(--accent)',
                  }}
                />
              </div>
            )
          })}

          {/* Hoy marker */}
          <div
            className="absolute -translate-x-1/2 text-center"
            style={{ left: x(hoy), top: 26 }}
          >
            <span
              className="block h-3 w-3 rounded-full bg-accent-strong"
              style={{ animation: 'sigpulse 2.4s var(--ease) infinite' }}
            />
            <span className="mono mt-1 block text-[10px] font-bold text-accent-strong">
              Hoy
            </span>
          </div>
        </div>

        <p className="mono mt-3 border-t border-hair pt-2 text-[11px] text-ink-3">
          {data?.gdd_acumulado.toLocaleString('es-DO')} GDD acumulados · base{' '}
          {data?.base_c}
          °C · {data?.gdd_por_dia_reciente} GDD/día recientes
        </p>
      </QueryState>
    </Panel>
  )
}
