/**
 * Purpose: Alert list for the SCADA screen — filter by severity, click a row to
 *          focus that zone on the map, acknowledge a row in place.
 * Inputs:  alert list + acknowledge mutation (useScada hooks); onFocusZona.
 * Outputs: A glass panel.
 */
import { Check } from 'lucide-react'
import { useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useAcknowledgeAlerta, useAlertas } from '@/hooks/useScada'
import { cn } from '@/lib/cn'
import { ago } from '@/lib/format'
import { codigoFromZonaId } from '@/lib/types'

type Filter = 'todas' | 'critico' | 'atencion' | 'pendientes'

const FILTERS: { key: Filter; label: string }[] = [
  { key: 'todas', label: 'Todas' },
  { key: 'pendientes', label: 'Sin reconocer' },
  { key: 'critico', label: 'Críticas' },
  { key: 'atencion', label: 'Atención' },
]

interface ScadaAlertsPanelProps {
  onFocusZona: (codigo: string) => void
}

export function ScadaAlertsPanel({ onFocusZona }: ScadaAlertsPanelProps) {
  const { data, isLoading, error } = useAlertas()
  const acknowledge = useAcknowledgeAlerta()
  const [filter, setFilter] = useState<Filter>('todas')

  const rows = (data ?? [])
    .filter((a) => {
      if (filter === 'todas') return true
      if (filter === 'pendientes') return !a.reconocida
      return a.severidad === filter
    })
    .sort((a, b) => {
      if (a.reconocida !== b.reconocida) return a.reconocida ? 1 : -1
      return b.timestamp.localeCompare(a.timestamp)
    })

  const pendientes = (data ?? []).filter((a) => !a.reconocida).length

  return (
    <Panel
      index="08"
      title={`Alertas · ${pendientes} sin reconocer`}
    >
      <div className="mb-3 flex flex-wrap gap-1.5">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            type="button"
            onClick={() => setFilter(f.key)}
            className={cn(
              'mono rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors',
              filter === f.key
                ? 'border-accent bg-accent text-white'
                : 'border-hair-2 bg-panel-2 text-ink-3 hover:text-ink',
            )}
          >
            {f.label}
          </button>
        ))}
      </div>
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={rows.length === 0}
        emptyLabel="Sin alertas para este filtro."
      >
        <ul className="flex max-h-[360px] flex-col overflow-y-auto">
          {rows.map((a) => (
            <li
              key={a.id}
              className={cn(
                'flex items-center gap-2 border-t border-hair py-2 first:border-t-0',
                a.reconocida && 'opacity-55',
              )}
            >
              <button
                type="button"
                onClick={() => onFocusZona(codigoFromZonaId(a.zona_id))}
                className={cn(
                  'mono shrink-0 rounded-[3px] px-1.5 py-0.5 text-[11px] font-bold tracking-[0.04em]',
                  a.severidad === 'critico'
                    ? 'bg-crit-tint text-crit'
                    : 'bg-warn-tint text-warn',
                )}
              >
                {a.severidad === 'critico' ? 'CRÍT' : 'ATEN'} · {codigoFromZonaId(a.zona_id)}
              </button>
              <span className="min-w-0 flex-1 truncate text-[12px] text-ink-2">{a.mensaje}</span>
              <span className="shrink-0 text-[11px] text-ink-3">{ago(a.timestamp)}</span>
              {a.reconocida ? (
                <span className="mono shrink-0 text-[10.5px] text-ok">reconocida</span>
              ) : (
                <button
                  type="button"
                  onClick={() => acknowledge.mutate(a.id)}
                  disabled={acknowledge.isPending}
                  className="shrink-0 rounded-[4px] border border-hair-2 bg-panel-2 p-1 text-ink-3 transition-colors hover:text-ok disabled:opacity-50"
                  aria-label={`Reconocer alerta de ${codigoFromZonaId(a.zona_id)}`}
                >
                  <Check className="size-3.5" strokeWidth={2.5} />
                </button>
              )}
            </li>
          ))}
        </ul>
      </QueryState>
    </Panel>
  )
}
