/**
 * Purpose: The catalogue of rules the analysis engine applies, each with an
 *          on/off switch. Turning one off stops that rule from raising alerts
 *          across the whole product.
 * Inputs:  ReglaAutomatizacion[]; the toggle mutation.
 * Outputs: A glass panel with the rule list.
 */
import { Panel } from '@/components/ui/Panel'
import { Toggle } from '@/components/ui/Toggle'
import type { useToggleRegla } from '@/hooks/useAutomatizacion'
import type { ReglaAutomatizacion } from '@/lib/types'

const CAMPO_LABEL: Record<string, string> = {
  humedad_optima_min_pct: 'humedad óptima mín.',
  dias_sin_riego_criticos: 'días sin riego críticos',
  umbral_termico_c: 'umbral térmico',
  ndvi_minimo: 'NDVI mínimo',
}

interface RulesListProps {
  reglas: ReglaAutomatizacion[]
  toggle: ReturnType<typeof useToggleRegla>
}

export function RulesList({ reglas, toggle }: RulesListProps) {
  return (
    <Panel index="01" title="Reglas del motor de análisis">
      <ul className="flex flex-col">
        {reglas.map((r) => (
          <li
            key={r.id}
            className="flex items-start gap-3 border-t border-hair py-3 first:border-t-0"
          >
            <Toggle
              checked={r.activa}
              disabled={toggle.isPending}
              label={`Regla ${r.nombre}`}
              onChange={(activa) => toggle.mutate({ ruleId: r.id, activa })}
            />
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[13px] font-semibold text-ink">{r.nombre}</span>
                <span
                  className={`mono rounded-[3px] px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                    r.tipo === 'recomendacion'
                      ? 'bg-accent-soft text-accent'
                      : 'bg-warn-tint text-warn'
                  }`}
                >
                  {r.tipo}
                </span>
                {!r.activa && (
                  <span className="mono text-[10.5px] uppercase text-ink-3">desactivada</span>
                )}
              </div>
              <p className="mt-0.5 text-[12px] text-ink-2">{r.descripcion}</p>
              {r.umbral_campo && (
                <p className="mono mt-1 text-[11px] text-ink-3">
                  Umbral: {CAMPO_LABEL[r.umbral_campo] ?? r.umbral_campo} — editable abajo
                </p>
              )}
            </div>
          </li>
        ))}
      </ul>
    </Panel>
  )
}
