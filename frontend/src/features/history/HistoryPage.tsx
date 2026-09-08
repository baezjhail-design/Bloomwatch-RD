/**
 * Purpose: History & Trends — pick a date range and a set of zones, then read
 *          the period through four views: the NDVI/moisture/temperature trend,
 *          irrigation per day, the end-of-period state distribution, and the
 *          exportable operational-event log.
 * Inputs:  useHistorial (one request per filter change); useScadaGrid for the
 *          full zone-code list.
 * Outputs: The History & Trends screen.
 */
import '@/lib/chartSetup'

import { useMemo, useState } from 'react'

import { Donut } from '@/components/ui/Donut'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useHistorial } from '@/hooks/useHistorial'
import { useScadaGrid } from '@/hooks/useScada'
import { ESTADO_META } from '@/lib/estado'

import { EventLogTable } from './EventLogTable'
import { HistoryFilters } from './HistoryFilters'
import { IrrigationChart } from './IrrigationChart'
import { TrendChart } from './TrendChart'

function isoDaysBefore(iso: string, days: number): string {
  const d = new Date(`${iso}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() - days)
  return d.toISOString().slice(0, 10)
}

export function HistoryPage() {
  const [range, setRange] = useState<{ desde: string; hasta: string } | null>(null)
  const [selected, setSelected] = useState<string[]>([])

  const grid = useScadaGrid()

  // Anchor the default window to the backend's clock (frozen in the demo), not
  // the browser's, so the screen is never empty and looks identical every run.
  const anchor = (grid.data?.generado_en ?? new Date().toISOString()).slice(0, 10)
  const desde = range?.desde ?? isoDaysBefore(anchor, 14)
  const hasta = range?.hasta ?? anchor
  const setDesde = (v: string) => setRange({ desde: v, hasta })
  const setHasta = (v: string) => setRange({ desde, hasta: v })
  const allCodes = useMemo(
    () =>
      [...(grid.data?.zonas ?? [])]
        .map((z) => z.codigo)
        .sort((a, b) => a.localeCompare(b)),
    [grid.data],
  )

  const historial = useHistorial(desde, hasta, selected)
  const d = historial.data

  return (
    <div className="flex flex-col gap-3.5">
      <HistoryFilters
        desde={desde}
        hasta={hasta}
        onDesde={setDesde}
        onHasta={setHasta}
        allCodes={allCodes}
        selected={selected}
        onSelected={setSelected}
      />

      <QueryState
        isLoading={historial.isLoading}
        error={historial.error}
        isEmpty={!!d && d.series.length === 0}
        emptyLabel="No hay lecturas en el rango elegido."
      >
        {d && (
          <>
            <TrendChart series={d.series} />

            <div className="grid gap-3.5 lg:grid-cols-[minmax(0,1fr)_320px]">
              <IrrigationChart dias={d.riego_por_dia} />

              <Panel index="03" title="Distribución por estado">
                <div className="flex items-center gap-4">
                  <Donut
                    segments={[
                      { key: 'optimo', value: d.distribucion.optimo, color: ESTADO_META.optimo.color },
                      { key: 'atencion', value: d.distribucion.atencion, color: ESTADO_META.atencion.color },
                      { key: 'critico', value: d.distribucion.critico, color: ESTADO_META.critico.color },
                    ]}
                    centerValue={String(
                      d.distribucion.optimo + d.distribucion.atencion + d.distribucion.critico,
                    )}
                    centerLabel="ZONAS"
                  />
                  <ul className="flex flex-col gap-2">
                    {(['optimo', 'atencion', 'critico'] as const).map((k) => (
                      <li key={k} className="flex items-center gap-2 text-[12px] text-ink-2">
                        <span
                          className="size-2.5 shrink-0"
                          style={{ background: ESTADO_META[k].color }}
                          aria-hidden
                        />
                        <span className="w-3 text-center text-[11px]" aria-hidden>
                          {ESTADO_META[k].glyph}
                        </span>
                        {ESTADO_META[k].label}
                        <b className="mono ml-auto font-bold text-ink">{d.distribucion[k]}</b>
                      </li>
                    ))}
                  </ul>
                </div>
                <p className="mt-3 border-t border-hair pt-2 text-[11px] text-ink-3">
                  Estado de cada zona al cierre del período.
                </p>
              </Panel>
            </div>

            <EventLogTable eventos={d.eventos} />
          </>
        )}
      </QueryState>
    </div>
  )
}
