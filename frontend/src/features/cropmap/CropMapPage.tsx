/**
 * Purpose: "Mapa de cultivos" — replaces the old schematic Satellite view with a
 *          real world/satellite map. Pick a candidate green zone (or draw one),
 *          read its NDVI / moisture / soil quality in the side panel, then add it
 *          to SCADA and focus monitoring there. Falls back to a clickable list
 *          when map tiles can't load (offline).
 * Inputs:  useZonasVerdes, useComputeAmbiente, useRegisterTerreno, useScadaGrid.
 * Outputs: The screen.
 */
import { useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/Button'
import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { useComputeAmbiente, useRegisterTerreno } from '@/hooks/useTerrenos'
import { ApiError } from '@/lib/api'
import type { Coordenada, ZonaVerde } from '@/lib/types'

import { CropMap } from './CropMap'
import { useZonasVerdes } from './useZonasVerdes'
import { ZoneInsightPanel, type ZoneInsight } from './ZoneInsightPanel'

type LatLng = [number, number]

function ringFrom(poly: Coordenada[]): [number, number][] {
  return poly.map((c) => [c.lon, c.lat])
}

function insightFromZona(z: ZonaVerde): ZoneInsight {
  return {
    nombre: z.nombre,
    poligono: z.poligono,
    centro: z.centro,
    hectareas: z.hectareas,
    ndvi: z.ndvi,
    humedad_suelo_pct: z.humedad_suelo_pct,
    temperatura_c: z.temperatura_c,
    calidad_tierra: z.calidad_tierra,
    fase_lunar: z.fase_lunar,
    origen: z.origen,
    sintetico: z.sintetico,
  }
}

export function CropMapPage() {
  const [bbox, setBbox] = useState<string | null>(null)
  const [offline, setOffline] = useState(false)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [drawing, setDrawing] = useState(false)
  const [vertices, setVertices] = useState<LatLng[]>([])
  const [drawnInsight, setDrawnInsight] = useState<ZoneInsight | null>(null)
  const [registeredCodigo, setRegisteredCodigo] = useState<string | null>(null)

  const zv = useZonasVerdes(bbox)
  const ambiente = useComputeAmbiente()
  const register = useRegisterTerreno()
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const zonas = useMemo(() => zv.data?.zonas ?? [], [zv.data])
  const selectedZona = zonas.find((z) => z.id === selectedId) ?? null
  const insight: ZoneInsight | null =
    drawnInsight ?? (selectedZona ? insightFromZona(selectedZona) : null)

  function selectZona(z: ZonaVerde) {
    setDrawnInsight(null)
    setVertices([])
    setDrawing(false)
    setRegisteredCodigo(null)
    setSelectedId(z.id)
  }

  function addVertex(p: LatLng) {
    setVertices((v) => [...v, p])
  }

  async function useDrawnZone() {
    if (vertices.length < 3) return
    const ring: [number, number][] = vertices.map(([lat, lng]) => [lng, lat])
    const amb = await ambiente.mutateAsync(ring)
    setSelectedId(null)
    setRegisteredCodigo(null)
    setDrawnInsight({
      nombre: 'Zona dibujada',
      poligono: vertices.map(([lat, lon]) => ({ lat, lon })),
      centro: { lat: amb.lat, lon: amb.lon },
      hectareas: amb.hectareas,
      ndvi: amb.ndvi,
      humedad_suelo_pct: amb.humedad_suelo_pct,
      temperatura_c: amb.temperatura_c,
      calidad_tierra: amb.calidad_tierra,
      fase_lunar: amb.fase_lunar,
      origen: amb.origen,
      sintetico: amb.sintetico,
    })
    setDrawing(false)
  }

  function registerSelected(focus: boolean) {
    if (!insight) return
    register.mutate(
      {
        nombre: insight.nombre === 'Zona dibujada' ? `Zona ${new Date().getTime() % 1000}` : insight.nombre,
        cultivo: 'tabaco',
        poligono: ringFrom(insight.poligono),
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
    <div className="grid items-start gap-3.5 lg:grid-cols-[minmax(0,1fr)_360px]">
      <Panel
        index="01"
        title="Mapa de cultivos"
        action={
          !offline && (
            <div className="flex gap-1.5">
              <Button
                variant={drawing ? 'primary' : 'ghost'}
                className="px-2.5 py-1 text-[11px]"
                onClick={() => {
                  setDrawing((d) => !d)
                  setVertices([])
                }}
              >
                {drawing ? 'Dibujando…' : 'Dibujar zona'}
              </Button>
              {vertices.length >= 3 && (
                <Button
                  variant="ghost"
                  className="px-2.5 py-1 text-[11px]"
                  onClick={useDrawnZone}
                  disabled={ambiente.isPending}
                >
                  Usar esta zona
                </Button>
              )}
            </div>
          )
        }
      >
        {offline ? (
          <OfflineList zonas={zonas} selectedId={selectedId} onSelect={selectZona} />
        ) : (
          <>
            <CropMap
              zonas={zonas}
              selectedId={selectedId}
              onSelect={selectZona}
              drawing={drawing}
              vertices={vertices}
              onVertex={addVertex}
              onBounds={setBbox}
              onOffline={() => setOffline(true)}
            />
            <p className="mt-2 text-[11px] text-ink-3">
              Capa satelital: Esri World Imagery · mapa: OpenStreetMap. Las zonas
              verdes son candidatos de vegetación estimados; tocá una para verla.
            </p>
          </>
        )}
      </Panel>

      <div className="flex flex-col gap-3.5">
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
                : null
            }
          />
        </QueryState>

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
