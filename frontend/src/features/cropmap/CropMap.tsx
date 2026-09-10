/**
 * Purpose: The interactive map for the satellite view. Esri World Imagery
 *          basemap, an optional NASA GIBS index/visual overlay, the candidate
 *          green zones, the registered SCADA zones, and every tool the rail can
 *          arm: draw a polygon or rectangle, measure a path, drop inspection
 *          pins, fly to a coordinate. All tool state comes from useMapTools.
 *          If tiles fail to load (offline) it reports up so the page can fall
 *          back to a clickable list.
 * Inputs:  green zones, registered SCADA zones, selection + handlers, onBounds,
 *          onOffline, and onGeometry (a closed polygon/rectangle ring, [lon,lat]).
 * Outputs: a Leaflet map.
 */
import 'leaflet/dist/leaflet.css'

import area from '@turf/area'
import { polygon as turfPolygon } from '@turf/helpers'
import type { LatLngExpression, LeafletMouseEvent } from 'leaflet'
import { useMemo, useState } from 'react'
import {
  CircleMarker,
  MapContainer,
  Polygon,
  Polyline,
  Popup,
  Rectangle,
  TileLayer,
  useMap,
  useMapEvents,
} from 'react-leaflet'

import type { ScadaZona, ZonaVerde } from '@/lib/types'

import { useTileLayers } from '@/hooks/useMapaLayers'
import { useMapTools } from './useMapTools'

type LatLng = [number, number]

const CENTER: LatLng = [19.42, -70.78]
const ESRI =
  'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
// A safe recent 8-day period start for the GIBS NDVI layer (frozen demo clock).
const GIBS_TIME = '2026-09-06'

const ESTADO_COLOR: Record<string, string> = {
  optimo: '#1c7a43',
  atencion: '#a35c07',
  critico: '#b02a1f',
}

function haversineM(a: LatLng, b: LatLng): number {
  const R = 6_371_008.8
  const dLat = ((b[0] - a[0]) * Math.PI) / 180
  const dLon = ((b[1] - a[1]) * Math.PI) / 180
  const lat1 = (a[0] * Math.PI) / 180
  const lat2 = (b[0] * Math.PI) / 180
  const h =
    Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2
  return 2 * R * Math.asin(Math.sqrt(h))
}

function ringHectares(ring: LatLng[]): number {
  if (ring.length < 3) return 0
  const closed = [...ring, ring[0]].map(([lat, lon]) => [lon, lat])
  return area(turfPolygon([closed])) / 10_000
}

// --- map-event handlers (one per armed tool) --------------------------

function BoundsReporter({ onBounds }: { onBounds: (bbox: string) => void }) {
  const map = useMapEvents({
    moveend() {
      const b = map.getBounds()
      onBounds(
        `${b.getWest().toFixed(5)},${b.getSouth().toFixed(5)},${b.getEast().toFixed(5)},${b
          .getNorth()
          .toFixed(5)}`,
      )
    },
  })
  return null
}

function PolygonHandler({ onGeometry }: { onGeometry: (ring: LatLng[]) => void }) {
  const vertices = useMapTools((s) => s.drawVertices)
  const pushVertex = useMapTools((s) => s.pushVertex)
  const clearDraw = useMapTools((s) => s.clearDraw)
  useMapEvents({
    click(e: LeafletMouseEvent) {
      pushVertex([e.latlng.lat, e.latlng.lng])
    },
    dblclick() {
      if (vertices.length >= 3) {
        onGeometry(vertices.map(([lat, lon]) => [lon, lat]))
        clearDraw()
      }
    },
  })
  return null
}

function RectangleHandler({ onGeometry }: { onGeometry: (ring: LatLng[]) => void }) {
  const map = useMap()
  const [start, setStart] = useState<LatLng | null>(null)
  const [preview, setPreview] = useState<LatLng | null>(null)
  useMapEvents({
    mousedown(e: LeafletMouseEvent) {
      map.dragging.disable()
      setStart([e.latlng.lat, e.latlng.lng])
      setPreview([e.latlng.lat, e.latlng.lng])
    },
    mousemove(e: LeafletMouseEvent) {
      if (start) setPreview([e.latlng.lat, e.latlng.lng])
    },
    mouseup(e: LeafletMouseEvent) {
      map.dragging.enable()
      if (!start) return
      const [y1, x1] = start
      const y2 = e.latlng.lat
      const x2 = e.latlng.lng
      setStart(null)
      setPreview(null)
      if (Math.abs(y1 - y2) < 1e-6 || Math.abs(x1 - x2) < 1e-6) return
      onGeometry([
        [x1, y1],
        [x2, y1],
        [x2, y2],
        [x1, y2],
      ])
    },
  })
  return start && preview ? (
    <Rectangle
      bounds={[start, preview]}
      pathOptions={{ color: '#2f5d86', weight: 2, dashArray: '6 4', fillOpacity: 0.15 }}
    />
  ) : null
}

function RulerHandler() {
  const path = useMapTools((s) => s.measurePath)
  const add = useMapTools((s) => s.addMeasurePoint)
  useMapEvents({
    click(e: LeafletMouseEvent) {
      add([e.latlng.lat, e.latlng.lng])
    },
  })
  if (path.length === 0) return null
  let dist = 0
  for (let i = 1; i < path.length; i += 1) dist += haversineM(path[i - 1], path[i])
  const ha = path.length >= 3 ? ringHectares(path) : 0
  const last = path[path.length - 1]
  return (
    <>
      <Polyline positions={path} pathOptions={{ color: '#f4c542', weight: 2.5, dashArray: '2 6' }} />
      {path.map((p, i) => (
        <CircleMarker
          key={i}
          center={p}
          radius={3}
          pathOptions={{ color: '#a35c07', fillColor: '#fff', fillOpacity: 1, weight: 2 }}
        />
      ))}
      <CircleMarker center={last} radius={0.1} pathOptions={{ opacity: 0 }}>
        <Popup autoPan={false}>
          <span className="mono text-[11px]">
            {dist < 1000 ? `${dist.toFixed(0)} m` : `${(dist / 1000).toFixed(2)} km`}
            {ha > 0 && ` · ${ha.toFixed(2)} ha`}
          </span>
        </Popup>
      </CircleMarker>
    </>
  )
}

function PinHandler() {
  const addPin = useMapTools((s) => s.addPin)
  useMapEvents({
    click(e: LeafletMouseEvent) {
      addPin(e.latlng.lat, e.latlng.lng)
    },
  })
  return null
}

function CoordinateSearchOverlay() {
  const map = useMap()
  const addPin = useMapTools((s) => s.addPin)
  const [value, setValue] = useState('')
  const [err, setErr] = useState(false)

  function go(evt: React.FormEvent) {
    evt.preventDefault()
    const m = value.trim().match(/^(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)$/)
    if (!m) {
      setErr(true)
      return
    }
    const lat = Number(m[1])
    const lon = Number(m[2])
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) {
      setErr(true)
      return
    }
    setErr(false)
    map.flyTo([lat, lon], 16, { duration: 0.8 })
    addPin(lat, lon)
  }

  return (
    <form
      onSubmit={go}
      className="glass absolute left-[52px] top-3 z-[500] flex items-center gap-1.5 rounded-[7px] p-2"
      style={{ animation: 'rise .3s cubic-bezier(0.16,1,0.3,1) both' }}
    >
      <input
        className={`mono w-[168px] rounded-[4px] border px-2 py-[5px] text-[11.5px] text-ink ${
          err ? 'border-crit' : 'border-hair-2'
        } bg-white/90 outline-none focus:border-accent focus:shadow-[0_0_0_3px_var(--color-accent-soft)]`}
        placeholder="19.4512, -70.7834"
        value={value}
        onChange={(e) => {
          setValue(e.target.value)
          setErr(false)
        }}
        aria-label="Latitud, longitud"
      />
      <button
        type="submit"
        className="rounded-[4px] bg-accent px-2.5 py-[5px] text-[11px] font-semibold text-white transition-colors hover:bg-accent-strong active:scale-95"
      >
        Ir
      </button>
    </form>
  )
}

// --- the map ---------------------------------------------------------

interface Props {
  zonas: ZonaVerde[]
  scadaZonas: ScadaZona[]
  selectedId: string | null
  onSelect: (z: ZonaVerde) => void
  onBounds: (bbox: string) => void
  onOffline: () => void
  onGeometry: (ring: LatLng[]) => void
}

export function CropMap({
  zonas,
  scadaZonas,
  selectedId,
  onSelect,
  onBounds,
  onOffline,
  onGeometry,
}: Props) {
  const activeTool = useMapTools((s) => s.activeTool)
  const activeLayer = useMapTools((s) => s.activeLayer)
  const showScada = useMapTools((s) => s.showScadaZones)
  const drawVertices = useMapTools((s) => s.drawVertices)
  const pins = useMapTools((s) => s.pins)
  const removePin = useMapTools((s) => s.removePin)
  const updatePinNote = useMapTools((s) => s.updatePinNote)
  const tiles = useTileLayers()

  const overlay = useMemo(
    () => tiles.data?.layers.find((l) => l.id === activeLayer) ?? null,
    [tiles.data, activeLayer],
  )
  const drawing = activeTool === 'polygon' || activeTool === 'rectangle'
  const cursor =
    drawing || activeTool === 'ruler' || activeTool === 'pin' ? 'crosshair' : 'grab'

  return (
    <div className="h-full overflow-hidden rounded-[7px] border border-hair bg-[#dfe6ea]">
      <MapContainer
        center={CENTER}
        zoom={13}
        scrollWheelZoom
        doubleClickZoom={!drawing}
        attributionControl={false}
        style={{ height: '100%', width: '100%', cursor }}
      >
        <TileLayer url={ESRI} maxZoom={19} eventHandlers={{ tileerror: onOffline }} />
        {overlay && (
          <TileLayer
            key={overlay.id}
            url={overlay.url_template}
            {...({ time: GIBS_TIME } as Record<string, unknown>)}
            opacity={0.72}
            maxZoom={9}
          />
        )}

        <BoundsReporter onBounds={onBounds} />
        {activeTool === 'polygon' && <PolygonHandler onGeometry={onGeometry} />}
        {activeTool === 'rectangle' && <RectangleHandler onGeometry={onGeometry} />}
        {activeTool === 'ruler' && <RulerHandler />}
        {activeTool === 'pin' && <PinHandler />}
        {activeTool === 'coordinate' && <CoordinateSearchOverlay />}

        {showScada &&
          scadaZonas.map((z) => (
            <Polygon
              key={`scada-${z.codigo}`}
              positions={z.poligono.map((c) => [c.lat, c.lon] as LatLng)}
              pathOptions={{
                color: ESTADO_COLOR[z.estado.estado] ?? '#5c6b76',
                weight: 2,
                fillOpacity: 0.12,
                dashArray: '1 0',
              }}
            />
          ))}

        {zonas.map((z) => {
          const selected = z.id === selectedId
          return (
            <Polygon
              key={z.id}
              positions={z.poligono.map((c) => [c.lat, c.lon] as LatLng)}
              eventHandlers={{ click: () => onSelect(z) }}
              pathOptions={{
                color: selected ? '#24486a' : '#1c7a43',
                weight: selected ? 3 : 1.5,
                fillColor: selected ? '#2f5d86' : '#1c7a43',
                fillOpacity: selected ? 0.4 : 0.22,
              }}
            />
          )
        })}

        {drawVertices.length > 0 && (
          <>
            <Polyline
              positions={
                (drawVertices.length >= 3
                  ? [...drawVertices, drawVertices[0]]
                  : drawVertices) as LatLngExpression[]
              }
              pathOptions={{ color: '#2f5d86', weight: 2.5, dashArray: '7 5' }}
            />
            {drawVertices.map((v, i) => (
              <CircleMarker
                key={i}
                center={v}
                radius={i === drawVertices.length - 1 ? 5 : 4}
                pathOptions={{ color: '#2f5d86', fillColor: '#fff', fillOpacity: 1, weight: 2 }}
              />
            ))}
          </>
        )}

        {pins.map((p) => (
          <CircleMarker
            key={p.id}
            center={[p.lat, p.lon]}
            radius={5}
            pathOptions={{ color: '#24486a', fillColor: '#2f5d86', fillOpacity: 1, weight: 2 }}
          >
            <Popup>
              <div className="flex w-[180px] flex-col gap-1.5">
                <span className="mono text-[10.5px] text-ink-3">
                  {p.lat.toFixed(4)}, {p.lon.toFixed(4)}
                </span>
                <textarea
                  className="w-full resize-none rounded-[4px] border border-hair-2 p-1.5 text-[11.5px]"
                  rows={2}
                  placeholder="Nota de campo (poste de sensor, entrada de agua…)"
                  value={p.nota}
                  onChange={(e) => updatePinNote(p.id, e.target.value)}
                />
                <button
                  type="button"
                  onClick={() => removePin(p.id)}
                  className="self-start text-[11px] font-semibold text-crit hover:underline"
                >
                  Quitar pin
                </button>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  )
}
