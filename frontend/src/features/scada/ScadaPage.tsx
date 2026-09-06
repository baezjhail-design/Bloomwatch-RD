/**
 * Purpose: SCADA map screen — grid of zones by state with detail panel and
 *          alerts. Built in a later iteration of this phase.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function ScadaPage() {
  return (
    <ScreenStub
      title="Mapa SCADA"
      summary="Grilla operativa del predio: cada zona pintada por su estado (óptimo / atención / crítico), con detalle por zona y gestión de alertas."
      modules={[
        'Grilla 6×4 de zonas coloreadas por estado, sobre el polígono del predio',
        'Panel de detalle por zona: humedad, temperatura, NDVI, último riego, factores de riesgo',
        'Lista de alertas recientes con reconocer / filtrar por severidad',
        'KPIs del predio: superficie monitoreada, zonas en alerta, salud general',
      ]}
    />
  )
}
