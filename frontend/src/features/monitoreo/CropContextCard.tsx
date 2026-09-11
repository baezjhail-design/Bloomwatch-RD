/**
 * Purpose: Answers the question a raw sensor reading can't — is this normal
 *          for the crop right now? Folds the zone's health verdict (score +
 *          reasons), its NDVI, last irrigation and any already-built active
 *          recommendation into one band, so a device reading is read next to
 *          the agronomic story, not in isolation.
 * Inputs:  DispositivoDetalle.contexto_cultivo (ZonaDetalle),
 *          DispositivoDetalle.recomendacion_activa_id.
 * Outputs: A glass panel with a status chip, stats and an optional link.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import { ESTADO_META } from '@/lib/estado'
import { dateTime, num } from '@/lib/format'
import type { ZonaDetalle } from '@/lib/types'

interface CropContextCardProps {
  contexto: ZonaDetalle | undefined
  recomendacionActivaId: string | null | undefined
  isLoading: boolean
  error: unknown
  onVerRecomendacion: () => void
}

export function CropContextCard({
  contexto,
  recomendacionActivaId,
  isLoading,
  error,
  onVerRecomendacion,
}: CropContextCardProps) {
  const meta = contexto ? ESTADO_META[contexto.estado.estado] : null

  return (
    <Panel
      title="Contexto de cultivo de la zona"
      action={
        meta && (
          <span
            className="mono inline-flex items-center gap-1.5 rounded-[4px] border px-1.5 py-0.5 text-[10.5px] font-bold uppercase tracking-[0.04em]"
            style={{ color: meta.color, background: meta.tint, borderColor: meta.line }}
          >
            <span aria-hidden>{meta.glyph}</span>
            {meta.label}
          </span>
        )
      }
    >
      <QueryState isLoading={isLoading} error={error}>
        {contexto && (
          <div className="flex flex-col gap-4">
            <dl className="grid grid-cols-2 gap-x-4 gap-y-3 sm:grid-cols-4">
              <Stat label="Salud de la zona" value={`${num(contexto.estado.score_salud, 0)} / 100`} />
              <Stat label="NDVI" value={contexto.ndvi != null ? num(contexto.ndvi, 2) : '—'} />
              <Stat
                label="Último riego"
                value={contexto.ultimo_riego ? dateTime(contexto.ultimo_riego) : 'sin registro'}
              />
              <Stat
                label="Dosis aplicada"
                value={
                  contexto.dosis_aplicada_l_m2 != null
                    ? `${num(contexto.dosis_aplicada_l_m2, 1)} L/m²`
                    : '—'
                }
              />
            </dl>

            {contexto.estado.factores_riesgo.length > 0 && (
              <div>
                <h5 className="mb-1.5 text-[11px] font-bold uppercase tracking-[0.13em] text-ink-3">
                  Factores de riesgo
                </h5>
                <ul className="flex flex-wrap gap-1.5">
                  {contexto.estado.factores_riesgo.map((f) => (
                    <li
                      key={f}
                      className={cn(
                        'mono rounded-[4px] border px-1.5 py-0.5 text-[10.5px]',
                        'border-hair bg-panel-2 text-ink-2',
                      )}
                    >
                      {f}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {recomendacionActivaId ? (
              <button
                type="button"
                onClick={onVerRecomendacion}
                className="mono w-fit text-left text-[11px] font-semibold text-accent underline-offset-2 transition-colors duration-150 ease-[var(--ease)] hover:text-accent-strong hover:underline"
              >
                esta zona tiene 1 recomendación activa →
              </button>
            ) : (
              <p className="text-[11px] text-ink-3">Sin recomendación activa para esta zona.</p>
            )}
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
      <dd className="mono mt-1 text-[16px] font-bold leading-tight text-ink">{value}</dd>
    </div>
  )
}
