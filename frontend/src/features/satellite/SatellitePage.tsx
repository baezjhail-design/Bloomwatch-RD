/**
 * Purpose: Satellite view — terrain registration, GeoJSON delimitation and the
 *          per-terrain environmental panel. Built in a later iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function SatellitePage() {
  return (
    <ScreenStub
      title="Vista satelital"
      summary="Registro de terrenos sobre imagen satelital y su lectura ambiental antes de darlos de alta en el SCADA."
      modules={[
        'Dos vistas de mapa (satelital y esquemática) con selección de terreno',
        'Delimitación de parcelas por GeoJSON (dibujo de polígonos, hectáreas con turf.js)',
        'Panel lateral: NDVI, humedad, temperatura, fase lunar, calidad de tierra',
        'Alta del terreno al SCADA en un clic',
      ]}
    />
  )
}
