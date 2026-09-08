/**
 * Purpose: SCADA map screen — the operational grid of the predio. KPI band on
 *          top; the zone map (schematic by default, geographic on toggle) with
 *          a legend; a detail panel and an alert list on the side rail.
 * Inputs:  useScada hooks (grid, KPIs, zone detail, alerts).
 * Outputs: The SCADA screen.
 */
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useScadaGrid, usePredioKpis } from '@/hooks/useScada'
import { cn } from '@/lib/cn'
import { ESTADO_META, ESTADO_ORDER } from '@/lib/estado'

import { KpiStrip } from './KpiStrip'
import { ScadaAlertsPanel } from './ScadaAlertsPanel'
import { ZoneDetailPanel } from './ZoneDetailPanel'
import { ZoneGeoMap } from './ZoneGeoMap'
import { ZoneSchematic } from './ZoneSchematic'

type View = 'esquema' | 'mapa'

export function ScadaPage() {
  const grid = useScadaGrid()
  const kpis = usePredioKpis()
  const [view, setView] = useState<View>('esquema')
  const [picked, setPicked] = useState<string | null>(null)

  // Effective selection: the user's pick, else the first critical zone (or the
  // first zone) once the grid has loaded — derived, no effect needed.
  const zonas = grid.data?.zonas ?? []
  const fallback =
    zonas.find((z) => z.estado.estado === 'critico')?.codigo ?? zonas[0]?.codigo ?? null
  const selected = picked ?? fallback
  const setSelected = setPicked

  return (
    <div className="flex flex-col gap-3.5">
      <KpiStrip
        kpis={kpis.data}
        predioNombre={grid.data?.predio_nombre}
        isLoading={kpis.isLoading}
        error={kpis.error}
      />

      <div className="grid items-start gap-3.5 lg:grid-cols-[minmax(0,1fr)_360px]">
        <Panel
          index="04"
          title="Mapa de zonas"
          action={
            <div className="flex gap-1">
              {(['esquema', 'mapa'] as View[]).map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setView(v)}
                  className={cn(
                    'mono rounded-full border px-2.5 py-0.5 text-[10.5px] font-semibold capitalize transition-colors',
                    view === v
                      ? 'border-accent bg-accent text-white'
                      : 'border-hair-2 bg-panel-2 text-ink-3 hover:text-ink',
                  )}
                >
                  {v}
                </button>
              ))}
            </div>
          }
        >
          <QueryState
            isLoading={grid.isLoading}
            error={grid.error}
            isEmpty={(grid.data?.zonas.length ?? 0) === 0}
          >
            {grid.data && (
              <>
                {view === 'esquema' ? (
                  <ZoneSchematic
                    zonas={grid.data.zonas}
                    selected={selected}
                    onSelect={setSelected}
                  />
                ) : (
                  <ZoneGeoMap
                    zonas={grid.data.zonas}
                    selected={selected}
                    onSelect={setSelected}
                  />
                )}
                <Legend />
              </>
            )}
          </QueryState>
        </Panel>

        <div className="flex flex-col gap-2">
          <ZoneDetailPanel codigo={selected} />
          <p className="px-1 text-[11px] text-ink-3">
            La predicción de esta zona a 6/12/24 h y su riesgo a 48 h están en{' '}
            <Link to="/prediccion" className="font-semibold text-accent">
              Predicción &amp; riego →
            </Link>
          </p>
        </div>
      </div>

      <ScadaAlertsPanel onFocusZona={setSelected} />
    </div>
  )
}

function Legend() {
  return (
    <div className="mt-3 flex flex-wrap gap-4 border-t border-hair pt-3">
      {ESTADO_ORDER.map((estado) => {
        const meta = ESTADO_META[estado]
        return (
          <span key={estado} className="flex items-center gap-1.5 text-[11.5px] text-ink-2">
            <span
              className="grid size-3.5 place-items-center rounded-[3px] text-[9px]"
              style={{ background: meta.tint, color: meta.color, border: `1px solid ${meta.line}` }}
              aria-hidden
            >
              {meta.glyph}
            </span>
            {meta.label}
          </span>
        )
      })}
    </div>
  )
}
