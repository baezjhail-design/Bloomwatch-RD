/**
 * Purpose: Log of recommendations a professional has already resolved — approved
 *          (with the approver's name) or discarded.
 * Inputs:  useRecomendacionesHistorial query result.
 * Outputs: A glass panel with the list.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useRecomendacionesHistorial } from '@/hooks/useRecomendaciones'
import { dateTime } from '@/lib/format'
import { codigoFromZonaId } from '@/lib/types'

export function ResolvedHistory() {
  const { data, isLoading, error } = useRecomendacionesHistorial()
  const rows = [...(data ?? [])]

  return (
    <Panel index="—" title={`Historial de decisiones · ${rows.length}`}>
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={rows.length === 0}
        emptyLabel="Todavía no se aprobó ni descartó ninguna recomendación en esta sesión."
      >
        <ul className="flex flex-col">
          {rows.map((r) => (
            <li
              key={r.id}
              className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-hair py-2 first:border-t-0"
            >
              <span className="mono text-[11.5px] font-bold text-ink">
                {codigoFromZonaId(r.zona_id)}
              </span>
              <span
                className={`mono rounded-[3px] px-1.5 py-0.5 text-[10.5px] font-bold uppercase ${
                  r.aprobada ? 'bg-ok-tint text-ok' : 'bg-panel-2 text-ink-3'
                }`}
              >
                {r.aprobada ? 'Aprobada' : 'Descartada'}
              </span>
              <span className="min-w-0 flex-1 truncate text-[12px] text-ink-2">{r.accion}</span>
              {r.aprobada && r.aprobada_por && (
                <span className="text-[11px] text-ink-3">por {r.aprobada_por}</span>
              )}
              <span className="mono text-[11px] text-ink-3">
                {dateTime(r.aprobada_en ?? r.descartada_en ?? r.timestamp)}
              </span>
            </li>
          ))}
        </ul>
      </QueryState>
    </Panel>
  )
}
