/**
 * Purpose: Satellite view — draw a parcel over the predio, read its environment,
 *          and register it into the SCADA in one step. Two reference modes;
 *          click to drop vertices, close into a polygon, see the live area
 *          (turf.js), then name it and register.
 * Inputs:  useScadaGrid (reference zones), useTerrenos, useComputeAmbiente,
 *          useRegisterTerreno.
 * Outputs: The Satellite view screen.
 */
import area from '@turf/area'
import { polygon as turfPolygon } from '@turf/helpers'
import { useMemo, useState } from 'react'

import { Button } from '@/components/ui/Button'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { cn } from '@/lib/cn'
import {
  type Ring,
  useComputeAmbiente,
  useRegisterTerreno,
  useTerrenos,
} from '@/hooks/useTerrenos'
import { useScadaGrid } from '@/hooks/useScada'
import { dateTime, num } from '@/lib/format'

import { EnvironmentPanel } from './EnvironmentPanel'
import { TerrainDrawMap } from './TerrainDrawMap'

type LatLng = [number, number]
type View = 'esquematica' | 'satelital'
const CROPS = ['tabaco', 'banano', 'cafe', 'aguacate', 'arroz']

/** [lat,lng] vertices -> GeoJSON ring [[lon,lat],...]. */
function toRing(vertices: LatLng[]): Ring {
  return vertices.map(([lat, lng]) => [lng, lat] as [number, number])
}

export function SatellitePage() {
  const grid = useScadaGrid()
  const terrenos = useTerrenos()
  const ambiente = useComputeAmbiente()
  const register = useRegisterTerreno()

  const [view, setView] = useState<View>('esquematica')
  const [drawing, setDrawing] = useState(false)
  const [vertices, setVertices] = useState<LatLng[]>([])
  const [ring, setRing] = useState<Ring | null>(null)
  const [nombre, setNombre] = useState('')
  const [cultivo, setCultivo] = useState(CROPS[0])

  const liveHa = useMemo(() => {
    if (vertices.length < 3) return null
    try {
      return area(turfPolygon([[...toRing(vertices), toRing(vertices)[0]]])) / 10_000
    } catch {
      return null
    }
  }, [vertices])

  function startDraw() {
    setDrawing(true)
    setVertices([])
    setRing(null)
    ambiente.reset()
    register.reset()
  }

  function closePolygon() {
    if (vertices.length < 3) return
    const r = toRing(vertices)
    setRing(r)
    setDrawing(false)
    ambiente.mutate(r)
  }

  function discard() {
    setDrawing(false)
    setVertices([])
    setRing(null)
    ambiente.reset()
  }

  function submitRegister() {
    if (!ring || !nombre.trim()) return
    register.mutate(
      { nombre: nombre.trim(), cultivo, poligono: ring },
      {
        onSuccess: () => {
          discard()
          setNombre('')
        },
      },
    )
  }

  return (
    <div className="grid items-start gap-3.5 xl:grid-cols-[minmax(0,1fr)_360px]">
      <Panel
        index="01"
        title="Registro de terreno"
        action={
          <div className="flex gap-1">
            {(['esquematica', 'satelital'] as View[]).map((v) => (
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
        <QueryState isLoading={grid.isLoading} error={grid.error}>
          <div className="mb-2 flex flex-wrap items-center gap-2">
            {!drawing && !ring && (
              <Button variant="primary" onClick={startDraw}>
                Dibujar terreno
              </Button>
            )}
            {drawing && (
              <>
                <Button
                  variant="primary"
                  onClick={closePolygon}
                  disabled={vertices.length < 3}
                >
                  Cerrar polígono ({vertices.length})
                </Button>
                <Button variant="ghost" onClick={() => setVertices((v) => v.slice(0, -1))} disabled={vertices.length === 0}>
                  Deshacer punto
                </Button>
                <Button variant="ghost" onClick={discard}>
                  Cancelar
                </Button>
              </>
            )}
            {ring && !drawing && (
              <>
                <span className="mono text-[12px] text-ink-2">
                  Polígono cerrado · {num(liveHa ?? 0, 2)} ha
                </span>
                <Button variant="ghost" onClick={discard}>
                  Descartar
                </Button>
              </>
            )}
            {drawing && liveHa != null && (
              <span className="mono text-[12px] text-ink-3">≈ {num(liveHa, 2)} ha</span>
            )}
          </div>

          <TerrainDrawMap
            zonas={grid.data?.zonas ?? []}
            terrenos={terrenos.data ?? []}
            showZonas={view === 'esquematica'}
            drawing={drawing}
            vertices={vertices}
            onAddVertex={(p) => setVertices((v) => [...v, p])}
          />
          <p className="mt-2 text-[11px] text-ink-3">
            {drawing
              ? 'Hacé clic en el mapa para agregar cada vértice. Con 3 o más, cerrá el polígono.'
              : 'Vista esquemática: las zonas del SCADA actual se muestran como referencia.'}
          </p>
        </QueryState>
      </Panel>

      <div className="flex flex-col gap-3.5">
        <EnvironmentPanel
          ambiente={ambiente.data}
          isLoading={ambiente.isPending}
          error={ambiente.error}
          hasPolygon={ring != null}
        />

        <Panel index="03" title="Alta al SCADA">
          {ring == null ? (
            <p className="text-[12px] text-ink-3">
              Cerrá un polígono para darlo de alta como nueva zona del SCADA.
            </p>
          ) : (
            <div className="flex flex-col gap-2.5">
              <label className="flex flex-col gap-1">
                <span className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">
                  Nombre del terreno
                </span>
                <input
                  value={nombre}
                  onChange={(e) => setNombre(e.target.value)}
                  placeholder="Lote norte"
                  className="rounded-[6px] border border-hair-2 bg-panel-solid px-2.5 py-1.5 text-[12.5px] text-ink outline-none focus:border-accent"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10.5px] uppercase tracking-[0.1em] text-ink-3">Cultivo</span>
                <select
                  value={cultivo}
                  onChange={(e) => setCultivo(e.target.value)}
                  className="mono rounded-[6px] border border-hair-2 bg-panel-solid px-2 py-1.5 text-[12.5px] capitalize text-ink outline-none focus:border-accent"
                >
                  {CROPS.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </label>
              <Button
                variant="primary"
                onClick={submitRegister}
                disabled={register.isPending || !nombre.trim()}
              >
                {register.isPending ? 'Registrando…' : 'Dar de alta al SCADA'}
              </Button>
              {register.error && (
                <p className="mono text-[11.5px] text-crit" role="alert">
                  {register.error instanceof Error
                    ? register.error.message
                    : 'No se pudo registrar el terreno.'}
                </p>
              )}
            </div>
          )}
        </Panel>

        <Panel index="—" title={`Terrenos registrados · ${terrenos.data?.length ?? 0}`}>
          <QueryState
            isLoading={terrenos.isLoading}
            error={terrenos.error}
            isEmpty={(terrenos.data?.length ?? 0) === 0}
            emptyLabel="Todavía no se registró ningún terreno en esta sesión."
          >
            <ul className="flex flex-col">
              {(terrenos.data ?? []).map((t) => (
                <li
                  key={t.id}
                  className="flex flex-wrap items-center gap-x-3 gap-y-0.5 border-t border-hair py-2 first:border-t-0"
                >
                  <span className="mono text-[12px] font-bold text-ink">{t.codigo}</span>
                  <span className="min-w-0 flex-1 truncate text-[12px] text-ink-2">{t.nombre}</span>
                  <span className="mono text-[11px] capitalize text-ink-3">{t.cultivo}</span>
                  <span className="mono text-[11px] text-ink-3">{num(t.hectareas, 2)} ha</span>
                  <span className="mono w-full text-[10.5px] text-ink-4">
                    {dateTime(t.registrado_en)}
                  </span>
                </li>
              ))}
            </ul>
          </QueryState>
        </Panel>
      </div>
    </div>
  )
}
