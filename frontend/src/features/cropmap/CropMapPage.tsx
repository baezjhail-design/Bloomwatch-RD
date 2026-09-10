/**
 * Purpose: The satellite view. A real satellite basemap with a collapsible tool
 *          rail (draw a polygon or rectangle, measure, drop pins, switch the
 *          index layer, fly to a coordinate), the candidate green zones and the
 *          registered SCADA zones on the map, a side panel with the selected
 *          parcel's environment read, and a fixed strip that declares the data
 *          source. Falls back to a clickable list when tiles cannot load.
 * Inputs:  useZonasVerdes, useScadaGrid, useComputeAmbiente, useRegisterTerreno,
 *          useMapTools, useTileLayers.
 * Outputs: the screen.
 */
import { useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/Button'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useScadaGrid } from '@/hooks/useScada'
import { useComputeAmbiente, useRegisterTerreno } from '@/hooks/useTerrenos'
import { useTileLayers } from '@/hooks/useMapaLayers'
import { ApiError } from '@/lib/api'
import type { AmbienteTerreno, Coordenada, ZonaVerde } from '@/lib/types'
import type { MetaOrigen } from '@/lib/origen'

import { CropMap } from './CropMap'
import { MapToolbar } from './MapToolbar'
import { SatelliteSourceBar } from './SatelliteSourceBar'
import { useMapTools } from './useMapTools'
import { useZonasVerdes } from './useZonasVerdes'
import { ZoneInsightPanel, type ZoneInsight } from './ZoneInsightPanel'

type Ring = [number, number][] // [lon, lat]

function ringFromCoords(poly: Coordenada[]): Ring {
  return poly.map((c) => [c.lon, c.lat])
}

function insightFromZona(z: ZonaVerde): ZoneInsight {
  return {
    nombre: z.nombre,
    poligono: z.poligono,
    centro: z.centro,
    hectareas: z.hectareas,
    ndvi: z.ndvi,
    ndwi: z.ndwi,
    ndviSerie: z.ndvi_serie_14d,
    humedadSuelo: z.humedad_suelo_pct,
    temperatura: z.temperatura_c,
    et0: z.et0_mm,
    lluvia24h: z.lluvia_mm_prox_24h,
    faseLunar: z.fase_lunar,
    calidadTierra: z.calidad_tierra,
    origen: z.origen,
    origenClima: z.origen_clima,
    sintetico: z.sintetico,
  }
}

function insightFromAmbiente(amb: AmbienteTerreno, ring: Ring): ZoneInsight {
  return {
    nombre: 'Zona dibujada',
    poligono: ring.map(([lon, lat]) => ({ lat, lon })),
    centro: { lat: amb.lat, lon: amb.lon },
    hectareas: amb.hectareas,
    ndvi: amb.ndvi,
    ndwi: amb.ndwi,
    ndviSerie: amb.ndvi_serie_14d,
    humedadSuelo: amb.humedad_suelo_pct,
    temperatura: amb.temperatura_c,
    et0: amb.et0_mm,
    lluvia24h: amb.lluvia_mm_prox_24h,
    faseLunar: amb.fase_lunar,
    calidadTierra: amb.calidad_tierra,
    origen: amb.origen,
    origenClima: amb.origen_clima,
    sintetico: amb.sintetico,
  }
}

export function CropMapPage() {
  const [bbox, setBbox] = useState<string | null>(null)
  const [offline, setOffline] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [drawnInsight, setDrawnInsight] = useState<ZoneInsight | null>(null)
  const [registeredCodigo, setRegisteredCodigo] = useState<string | null>(null)

  const expanded = useMapTools((s) => s.expanded)
  const activeTool = useMapTools((s) => s.activeTool)
  const drawVertices = useMapTools((s) => s.drawVertices)
  const clearDraw = useMapTools((s) => s.clearDraw)

  const zv = useZonasVerdes(bbox)
  const scada = useScadaGrid()
  const ambiente = useComputeAmbiente()
  const register = useRegisterTerreno()
  const tiles = useTileLayers()
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const zonas = useMemo(() => zv.data?.zonas ?? [], [zv.data])
  const scadaZonas = useMemo(() => scada.data?.zonas ?? [], [scada.data])
  const selectedZona = zonas.find((z) => z.id === selectedId) ?? null
  const insight: ZoneInsight | null =
    drawnInsight ?? (selectedZona ? insightFromZona(selectedZona) : null)

  const cropOrigen: MetaOrigen | null = insight?.origen ?? null
  const climaOrigen: MetaOrigen | null = insight?.origenClima ?? null

  function selectZona(z: ZonaVerde) {
    setDrawnInsight(null)
    clearDraw()
    setRegisteredCodigo(null)
    setSelectedId(z.id)
  }

  async function onGeometry(ring: Ring) {
    setSelectedId(null)
    setRegisteredCodigo(null)
    const amb = await ambiente.mutateAsync(ring)
    setDrawnInsight(insightFromAmbiente(amb, ring))
  }

  async function closePolygon() {
    if (drawVertices.length < 3) return
    const ring: Ring = drawVertices.map(([lat, lon]) => [lon, lat])
    clearDraw()
    await onGeometry(ring)
  }

  function registerSelected(focus: boolean) {
    if (!insight) return
    register.mutate(
      {
        nombre:
          insight.nombre === 'Zona dibujada'
            ? `Zona ${new Date().getTime() % 1000}`
            : insight.nombre,
        cultivo: 'tabaco',
        poligono: ringFromCoords(insight.poligono),
      },
      {
        onSuccess: (t) => {
          setRegisteredCodigo(t.codigo)
          void queryClient.invalidateQueries({ queryKey: ['scada'] })
          void queryClient.invalidateQueries({ queryKey: ['kpis'] })
          if (focus) setTimeout(() => navigate('/scada'), 700)
        },
      },
    )
  }

  return (
    <div
      className="grid items-start gap-3 transition-[grid-template-columns] duration-[420ms] ease-[cubic-bezier(0.16,1,0.3,1)] max-[1180px]:grid-cols-[var(--rail)_1fr]"
      style={
        {
          gridTemplateColumns: `var(--rail) minmax(0,1fr) ${expanded ? '340px' : '372px'}`,
          ['--rail' as string]: expanded ? '210px' : '48px',
        } as React.CSSProperties
      }
    >
      <MapToolbar />

      <Panel
        index="01"
        title="Vista satelital"
        className="max-[1180px]:col-span-2"
        action={
          !offline &&
          activeTool === 'polygon' &&
          drawVertices.length >= 3 && (
            <Button
              variant="primary"
              className="px-2.5 py-1 text-[11px]"
              onClick={closePolygon}
              disabled={ambiente.isPending}
            >
              Cerrar polígono
            </Button>
          )
        }
      >
        {offline ? (
          <OfflineList zonas={zonas} selectedId={selectedId} onSelect={selectZona} />
        ) : (
          <>
            <div className="relative h-[600px]">
              <CropMap
                zonas={zonas}
                scadaZonas={scadaZonas}
                selectedId={selectedId}
                onSelect={selectZona}
                onBounds={setBbox}
                onOffline={() => setOffline(true)}
                onGeometry={onGeometry}
              />
              <SatelliteSourceBar origen={cropOrigen} origenClima={climaOrigen} />
            </div>
            <p className="mt-2 text-[11px] text-ink-3">
              {activeTool === 'polygon' &&
                'Clic para agregar vértices; doble clic para cerrar el polígono.'}
              {activeTool === 'rectangle' && 'Arrastrá para dibujar un rectángulo.'}
              {activeTool === 'ruler' && 'Clic para medir distancia y área.'}
              {activeTool === 'pin' && 'Clic para dejar un pin con nota de campo.'}
              {(activeTool === null ||
                activeTool === 'coordinate' ||
                activeTool === 'compare' ||
                activeTool === 'layers' ||
                activeTool === 'scada' ||
                activeTool === 'export') &&
                'Base: Esri World Imagery. Las zonas verdes son candidatos de vegetación; tocá una para verla.'}
            </p>
          </>
        )}
      </Panel>

      <div className="flex flex-col gap-3 max-[1180px]:col-span-2">
        <QueryState isLoading={zv.isLoading} error={zv.error}>
          <ZoneInsightPanel
            insight={insight}
            onRegister={() => registerSelected(true)}
            registering={register.isPending}
            registeredCodigo={registeredCodigo}
            error={
              register.isError
                ? register.error instanceof ApiError
                  ? register.error.message
                  : 'No se pudo agregar la zona.'
                : ambiente.isError
                  ? 'No se pudo leer el ambiente de la zona dibujada.'
                  : null
            }
          />
        </QueryState>

        {tiles.data && tiles.data.layers.length > 0 && <LayerPanel />}

        {offline && (
          <Panel index="03" title="Sin conexión">
            <p className="text-[12px] text-ink-3">
              No se pudieron cargar los mapas. Seguís pudiendo seleccionar zonas de
              la lista y agregarlas al SCADA; la vista de mapa vuelve al recuperar
              la conexión.
            </p>
          </Panel>
        )}
      </div>
    </div>
  )
}

function LayerPanel() {
  const tiles = useTileLayers()
  const activeLayer = useMapTools((s) => s.activeLayer)
  const setLayer = useMapTools((s) => s.setLayer)
  const options = [
    { id: 'base', nombre: 'Satélite (color real)' },
    ...(tiles.data?.layers ?? []).map((l) => ({ id: l.id, nombre: l.nombre })),
  ]
  return (
    <Panel index="03" title="Capas del mapa">
      <div className="flex flex-col gap-1">
        {options.map((o) => (
          <button
            key={o.id}
            type="button"
            onClick={() => setLayer(o.id)}
            className={`flex items-center gap-2 rounded-[6px] px-2.5 py-1.5 text-left text-[12px] transition-colors ${
              activeLayer === o.id
                ? 'bg-accent-soft font-semibold text-accent'
                : 'text-ink-2 hover:bg-panel-2'
            }`}
          >
            <span
              className={`size-2 rounded-full ${activeLayer === o.id ? 'bg-accent' : 'bg-hair-2'}`}
            />
            {o.nombre}
          </button>
        ))}
      </div>
      <p className="mt-2 text-[10.5px] text-ink-4">
        Capas de índice: NASA GIBS (VIIRS/MODIS), mosaico diario, latencia ~3 h.
      </p>
    </Panel>
  )
}

function OfflineList({
  zonas,
  selectedId,
  onSelect,
}: {
  zonas: ZonaVerde[]
  selectedId: string | null
  onSelect: (z: ZonaVerde) => void
}) {
  return (
    <ul className="flex flex-col divide-y divide-hair rounded-[7px] border border-hair">
      {zonas.map((z) => (
        <li key={z.id}>
          <button
            type="button"
            onClick={() => onSelect(z)}
            className={`flex w-full items-center justify-between px-3 py-2 text-left text-[12.5px] transition-colors hover:bg-panel-2 ${
              z.id === selectedId ? 'bg-accent-soft font-semibold text-accent' : 'text-ink-2'
            }`}
          >
            <span>{z.nombre}</span>
            <span className="mono text-[11px] text-ink-3">
              NDVI {z.ndvi.toFixed(2)} · {z.hectareas.toFixed(1)} ha
            </span>
          </button>
        </li>
      ))}
    </ul>
  )
}
