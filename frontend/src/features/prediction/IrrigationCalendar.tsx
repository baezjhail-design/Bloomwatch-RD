/**
 * Purpose: The external irrigation system's upcoming schedule, day by day. This
 *          is read from the partner system — Bloom Watch shows it, it does not
 *          set it.
 * Inputs:  RiegoProgramadoDia[].
 * Outputs: A glass panel with a day list.
 */
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { num } from '@/lib/format'
import type { RiegoProgramadoDia } from '@/lib/types'

const WEEKDAY = new Intl.DateTimeFormat('es-DO', { weekday: 'short' })
const DAYMONTH = new Intl.DateTimeFormat('es-DO', { day: '2-digit', month: 'short' })

function localDate(iso: string): Date {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}

interface IrrigationCalendarProps {
  dias: RiegoProgramadoDia[]
  isLoading: boolean
  error: unknown
}

export function IrrigationCalendar({ dias, isLoading, error }: IrrigationCalendarProps) {
  return (
    <Panel index="03" title="Calendario de riego del sistema externo">
      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={dias.length === 0}
        emptyLabel="El sistema externo no tiene riegos programados en la ventana."
      >
        <ul className="flex flex-col gap-2">
          {dias.map((dia) => {
            const date = localDate(dia.fecha)
            return (
              <li
                key={dia.fecha}
                className="flex gap-3 rounded-[7px] border border-hair bg-panel-2 px-3 py-2"
              >
                <div className="w-12 shrink-0 text-center">
                  <div className="mono text-[10.5px] uppercase text-ink-3">
                    {WEEKDAY.format(date)}
                  </div>
                  <div className="mono text-[13px] font-bold text-ink">
                    {DAYMONTH.format(date)}
                  </div>
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap gap-1.5">
                    {dia.eventos.map((e, i) => (
                      <span
                        key={`${e.zona_codigo}-${i}`}
                        className="mono rounded-[5px] border border-hair-2 bg-panel-solid px-2 py-0.5 text-[11px] text-ink-2"
                      >
                        <span className="font-bold text-ink">{e.zona_codigo}</span>
                        {'  '}
                        {num(e.dosis_l_m2, 1)} L/m² · {e.hora}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="shrink-0 text-right">
                  <div className="mono text-[13px] font-bold text-ink">
                    {num(dia.dosis_total_l_m2, 1)}
                  </div>
                  <div className="text-[10px] uppercase tracking-[0.08em] text-ink-3">L/m² día</div>
                </div>
              </li>
            )
          })}
        </ul>
      </QueryState>
    </Panel>
  )
}
