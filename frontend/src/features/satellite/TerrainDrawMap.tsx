/**
 * Purpose: The map for the Satellite view. Two reference modes (esquemática
 *          shows the existing SCADA zones; satelital hides them). While drawing,
 *          each click drops a vertex; three or more vertices can be closed into a
 *          parcel. Registered parcels render as filled polygons. No basemap
 *          tiles — a live demo must not depend on a tile service.
 * Inputs:  existing zones, registered terrenos, draw state + click handler.
 * Outputs: A Leaflet map, ~520px tall.
 */
import 'leaflet/dist/leaflet.css'

import type { LatLngExpression } from 'leaflet'
import { useMemo } from 'react'
import {
  CircleMarker,
  MapContainer,
  Polygon,
  Polyline,
  Tooltip,
  useMapEvents,
} from 'react-leaflet'

import type { ScadaZona, TerrenoRegistrado } from '@/lib/types'

type LatLng = [number, number]

function ClickCollector({ onClick, active }: { onClick: (p: LatLng) => void; active: boolean }) {
  useMapEvents({
    click(e) {
      if (active) onClick([e.latlng.lat, e.latlng.lng])
    },
  })
  return null
}

interface TerrainDrawMapProps {
  zonas: ScadaZona[]
  terrenos: TerrenoRegistrado[]
  showZonas: boolean
  drawing: boolean
  vertices: LatLng[]
  onAddVertex: (p: LatLng) => void
}

export function TerrainDrawMap({
  zonas,
  terrenos,
  showZonas,
  drawing,
  vertices,
  onAddVertex,
}: TerrainDrawMapProps) {
  const bounds = useMemo(() => {
    const pts = zonas.flatMap((z) => z.poligono.map((c) => [c.lat, c.lon] as LatLng))
    for (const t of terrenos) for (const c of t.poligono) pts.push([c.lat, c.lon])
    if (pts.length === 0) return null
    const lats = pts.map((p) => p[0])
    const lons = pts.map((p) => p[1])
    return [
      [Math.min(...lats), Math.min(...lons)],
      [Math.max(...lats), Math.max(...lons)],
    ] as [LatLng, LatLng]
  }, [zonas, terrenos])

  if (!bounds) return null

  return (
    <div className="h-[520px] overflow-hidden rounded-[7px] border border-hair bg-[#e9eef3]">
      <MapContainer
        bounds={bounds}
        boundsOptions={{ padding: [40, 40] }}
        scrollWheelZoom={false}
        attributionControl={false}
        style={{
          height: '100%',
          width: '100%',
          background: '#e9eef3',
          cursor: drawing ? 'crosshair' : 'grab',
        }}
      >
        <ClickCollector active={drawing} onClick={onAddVertex} />

        {showZonas &&
          zonas.map((z) => (
            <Polygon
              key={z.codigo}
              positions={z.poligono.map((c) => [c.lat, c.lon] as LatLng)}
              pathOptions={{ color: '#8a97a1', weight: 1, fillColor: '#8a97a1', fillOpacity: 0.08 }}
            >
              <Tooltip direction="center" permanent className="scada-zone-label">
                {z.codigo}
              </Tooltip>
            </Polygon>
          ))}

        {terrenos.map((t) => (
          <Polygon
            key={t.id}
            positions={t.poligono.map((c) => [c.lat, c.lon] as LatLng)}
            pathOptions={{ color: '#2f5d86', weight: 2, fillColor: '#2f5d86', fillOpacity: 0.22 }}
          >
            <Tooltip direction="center" permanent className="scada-zone-label">
              {t.codigo} · {t.nombre}
            </Tooltip>
          </Polygon>
        ))}

        {vertices.length > 0 && (
          <>
            <Polyline
              positions={
                (vertices.length >= 3
                  ? [...vertices, vertices[0]]
                  : vertices) as LatLngExpression[]
              }
              pathOptions={{ color: '#b5670c', weight: 2, dashArray: '4 3' }}
            />
            {vertices.map((v, i) => (
              <CircleMarker
                key={i}
                center={v}
                radius={4}
                pathOptions={{ color: '#b5670c', fillColor: '#fff', fillOpacity: 1, weight: 2 }}
              />
            ))}
          </>
        )}
      </MapContainer>
    </div>
  )
}
