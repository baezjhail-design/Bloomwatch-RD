/**
 * Purpose: The interactive map for "Mapa de cultivos". A real world basemap
 *          (OpenStreetMap) plus a satellite layer (Esri World Imagery, no API
 *          key), the candidate green zones as clickable polygons, and a
 *          draw-your-own mode. If tiles fail to load (no internet), it reports
 *          offline so the page can fall back to the schematic grid.
 * Inputs:  green zones, selection, draw state + handlers, onBounds, onOffline.
 * Outputs: A Leaflet map, ~560px tall.
 */
import 'leaflet/dist/leaflet.css'

import type { LatLngExpression } from 'leaflet'
import {
  CircleMarker,
  LayersControl,
  MapContainer,
  Polygon,
  Polyline,
  TileLayer,
  useMapEvents,
} from 'react-leaflet'

import type { ZonaVerde } from '@/lib/types'

type LatLng = [number, number]

// Demo predio (Cibao tobacco belt).
const CENTER: LatLng = [19.42, -70.78]

function BoundsReporter({ onBounds }: { onBounds: (bbox: string) => void }) {
  const map = useMapEvents({
    moveend() {
      const b = map.getBounds()
      onBounds(
        `${b.getWest().toFixed(5)},${b.getSouth().toFixed(5)},${b
          .getEast()
          .toFixed(5)},${b.getNorth().toFixed(5)}`,
      )
    },
  })
  return null
}

function DrawCollector({
  active,
  onVertex,
}: {
  active: boolean
  onVertex: (p: LatLng) => void
}) {
  useMapEvents({
    click(e) {
      if (active) onVertex([e.latlng.lat, e.latlng.lng])
    },
  })
  return null
}

interface Props {
  zonas: ZonaVerde[]
  selectedId: string | null
  onSelect: (z: ZonaVerde) => void
  drawing: boolean
  vertices: LatLng[]
  onVertex: (p: LatLng) => void
  onBounds: (bbox: string) => void
  onOffline: () => void
}

export function CropMap({
  zonas,
  selectedId,
  onSelect,
  drawing,
  vertices,
  onVertex,
  onBounds,
  onOffline,
}: Props) {
  return (
    <div className="h-[560px] overflow-hidden rounded-[7px] border border-hair bg-[#dfe6ea]">
      <MapContainer
        center={CENTER}
        zoom={13}
        scrollWheelZoom
        attributionControl={false}
        style={{ height: '100%', width: '100%', cursor: drawing ? 'crosshair' : 'grab' }}
      >
        <LayersControl position="topright">
          <LayersControl.BaseLayer checked name="Satélite">
            <TileLayer
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              maxZoom={19}
              eventHandlers={{ tileerror: onOffline }}
            />
          </LayersControl.BaseLayer>
          <LayersControl.BaseLayer name="Mapa">
            <TileLayer
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
              maxZoom={19}
              eventHandlers={{ tileerror: onOffline }}
            />
          </LayersControl.BaseLayer>
        </LayersControl>

        <BoundsReporter onBounds={onBounds} />
        <DrawCollector active={drawing} onVertex={onVertex} />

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
