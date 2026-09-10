/**
 * Purpose: A harvest-yield estimate for the zone, derived from the projected
 *          health score at the ripening/harvest milestone. It is an estimate off
 *          the score model, not a yield predictor, and is labelled as such.
 * Inputs:  the zone code.
 * Outputs: A compact glass panel with one count-up figure.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useFenologiaZona, useProyeccionZona } from '@/hooks/usePrediccion'
import { num } from '@/lib/format'

// Dried cigar-tobacco leaf: roughly 1.4 t/ha at a poor score, ~2.8 at a top one.
const YIELD_MIN_T_HA = 1.4
const YIELD_SPAN_T_HA = 1.4

interface YieldEstimateCardProps {
  codigo: string
}

export function YieldEstimateCard({ codigo }: YieldEstimateCardProps) {
  const proy = useProyeccionZona(codigo, 90)
  const feno = useFenologiaZona(codigo)

  const curva = proy.data?.con_recomendacion ?? []
  const cosecha = feno.data?.hitos.find((h) => h.nombre === 'cosecha')
  const diaActual = feno.data?.dia_actual ?? 0

  let scoreCosecha: number | null = null
  if (curva.length > 0) {
    const rel = cosecha ? cosecha.dia_estimado - diaActual : curva.length
    const idx = Math.min(Math.max(rel, 1), curva.length) - 1
    scoreCosecha = curva[idx]?.valor ?? curva[curva.length - 1]?.valor ?? null
  }

  const tHa =
    scoreCosecha == null
      ? 0
      : YIELD_MIN_T_HA + (scoreCosecha / 100) * YIELD_SPAN_T_HA

  return (
    <Panel title={`Cosecha estimada · Zona ${codigo}`}>
      <QueryState
        isLoading={proy.isLoading || feno.isLoading}
        error={proy.error ?? feno.error}
        isEmpty={scoreCosecha == null}
      >
        <div className="mono font-semibold tracking-tight text-ink" style={{ fontSize: '2.4rem', lineHeight: 1 }}>
          {num(tHa, 2)}
          <span className="ml-1 text-[0.36em] font-bold text-ink-3">t/ha</span>
        </div>
        <p className="mt-1 text-[12px] text-ink-2">
          estimación derivada del score de salud proyectado a cosecha
          {cosecha ? ` (${cosecha.fecha_estimada})` : ''}. No es una predicción de
          rendimiento medida.
        </p>
      </QueryState>
    </Panel>
  )
}
