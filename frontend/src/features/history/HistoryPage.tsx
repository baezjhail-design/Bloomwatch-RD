/**
 * Purpose: History & trends — time-series and distribution charts over a chosen
 *          date range and zone set. Built in a later iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function HistoryPage() {
  return (
    <ScreenStub
      title="Historial y tendencias"
      summary="Evolución del predio en el período elegido, con exportación de la bitácora operativa."
      modules={[
        'Selector de rango de fechas y de zonas',
        'Líneas (Chart.js): NDVI, humedad y temperatura en el tiempo',
        'Barras: eventos de riego por día con dosis aplicada',
        'Dona: distribución de zonas por estado en el período',
        'Tabla ordenable de eventos operativos, exportable a CSV',
      ]}
    />
  )
}
