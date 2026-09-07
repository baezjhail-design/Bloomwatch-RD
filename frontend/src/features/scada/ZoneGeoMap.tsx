/**
 * Purpose: Geographic view of the predio — each zone drawn as its real polygon
 *          on a light basemap, filled by state. Secondary to the schematic view
 *          because it needs map tiles; the schematic never does.
 * Inputs:  ScadaGrid zones; selected code; onSelect callback.
 * Outputs: A Leaflet map, ~420px tall.
 */
import 'leaflet/dist/leaflet.css'

import { useMemo } from 'react'
import { MapContainer, Polygon, Tooltip } from 'react-leaflet'

import { ESTADO_META } from '@/lib/estado'
import { num } from '@/lib/format'
import type { ScadaZona } from '@/lib/types'

interface ZoneGeoMapProps {
  zonas: ScadaZona[]
  selected: string | null
  onSelect: (codigo: string) => void
}

export function ZoneGeoMap({ zonas, selected, onSelect }: ZoneGeoMapProps) {
  const { center, bounds } = useMemo(() => {
    const pts = zonas.flatMap((z) => z.poligono.map((c) => [c.lat, c.lon] as [number, number]))
    const lats = pts.map((p) => p[0])
    const lons = pts.map((p) => p[1])
    const mid: [number, number] = [
      (Math.min(...lats) + Math.max(...lats)) / 2,
      (Math.min(...lons) + Math.max(...lons)) / 2,
    ]
    return {
      center: mid,
      bounds: [
        [Math.min(...lats), Math.min(...lons)],
        [Math.max(...lats), Math.max(...lons)],
      ] as [[number, number], [number, number]],
    }
  }, [zonas])

  if (zonas.length === 0) return null

  return (
    <div className="h-[420px] overflow-hidden rounded-[7px] border border-hair bg-[#e9eef3]">
      {/* No basemap tiles on purpose: the zone polygons carry the information
          and a live demo must not depend on an external tile service. */}
      <MapContainer
        center={center}
        bounds={bounds}
        boundsOptions={{ padding: [28, 28] }}
        scrollWheelZoom={false}
        attributionControl={false}
        style={{ height: '100%', width: '100%', background: '#e9eef3' }}
      >
        {zonas.map((z) => {
          const meta = ESTADO_META[z.estado.estado]
          const isSelected = z.codigo === selected
          return (
            <Polygon
              key={z.codigo}
              positions={z.poligono.map((c) => [c.lat, c.lon] as [number, number])}
              pathOptions={{
                color: meta.color,
                weight: isSelected ? 3 : 1,
                fillColor: meta.color,
                fillOpacity: isSelected ? 0.5 : 0.28,
              }}
              eventHandlers={{ click: () => onSelect(z.codigo) }}
            >
              <Tooltip direction="center" permanent className="scada-zone-label">
                {z.codigo}
                {z.resumen.humedad_suelo_pct != null && (
                  <> · {num(z.resumen.humedad_suelo_pct)}%</>
                )}
              </Tooltip>
            </Polygon>
          )
        })}
      </MapContainer>
    </div>
  )
}
