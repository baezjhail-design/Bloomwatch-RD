/**
 * Purpose: One active recommendation — the proposed action, why, its parameters,
 *          the model's confidence, the always-visible human-decision legend, and
 *          the approve / discard actions.
 * Inputs:  a Recomendacion, the zone's current estado (for context), and
 *          approve / discard handlers + a disabled flag.
 * Outputs: A glass panel card.
 */
import { Panel } from '@/components/ui/Panel'
import { Button } from '@/components/ui/Button'
import { type Estado, StatusChip } from '@/components/ui/StatusChip'
import { ago, num, pct } from '@/lib/format'
import { codigoFromZonaId, type Recomendacion } from '@/lib/types'

const PARAM_LABEL: Record<string, string> = {
  dosis_l_m2: 'Dosis',
  ventana_horas: 'Ventana',
  modo: 'Modo',
  tipo: 'Tipo',
}

function formatParam(key: string, value: unknown): string {
  if (key === 'dosis_l_m2') return `${num(Number(value), 1)} L/m²`
  if (key === 'ventana_horas') return `${value} h`
  return String(value)
}

interface RecommendationCardProps {
  rec: Recomendacion
  estado?: Estado
  onApprove: () => void
  onDiscard: () => void
  disabled?: boolean
}

export function RecommendationCard({
  rec,
  estado,
  onApprove,
  onDiscard,
  disabled,
}: RecommendationCardProps) {
  const codigo = codigoFromZonaId(rec.zona_id)
  const params = Object.entries(rec.parametros).filter(([k]) => k !== 'tipo')

  return (
    <Panel
      index={codigo}
      title={`Zona ${codigo}`}
      action={
        <div className="flex items-center gap-2">
          {estado && <StatusChip estado={estado} size="sm" />}
          <span className="text-[11px] text-ink-3">{ago(rec.timestamp)}</span>
        </div>
      }
    >
      <p className="text-[14px] font-semibold text-ink">{rec.accion}</p>
      <p className="mt-1.5 text-[12.5px] text-ink-2">{rec.justificacion}</p>

      {params.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {params.map(([k, v]) => (
            <span
              key={k}
              className="mono rounded-[5px] border border-hair-2 bg-panel-2 px-2 py-1 text-[11px] text-ink-2"
            >
              <span className="text-ink-3">{PARAM_LABEL[k] ?? k}: </span>
              {formatParam(k, v)}
            </span>
          ))}
        </div>
      )}

      <div className="mt-3">
        <div className="flex items-center justify-between text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
          <span>Confianza del modelo</span>
          <span className="mono text-ink-2">{pct(rec.confianza * 100)}</span>
        </div>
        <div className="mt-1 h-2 overflow-hidden rounded-[3px] border border-hair-2 bg-panel-2">
          <div
            className="h-full rounded-[2px] bg-accent"
            style={{ width: `${Math.round(rec.confianza * 100)}%` }}
          />
        </div>
      </div>

      <p className="mt-3 rounded-[6px] border border-warn-line bg-warn-tint px-2.5 py-1.5 text-[11.5px] font-medium text-warn">
        La decisión final y su ejecución las toma el profesional a cargo.
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        <Button variant="primary" onClick={onApprove} disabled={disabled}>
          Aprobar y enviar al sistema de riego
        </Button>
        <Button variant="ghost" onClick={onDiscard} disabled={disabled}>
          Descartar
        </Button>
      </div>
    </Panel>
  )
}
