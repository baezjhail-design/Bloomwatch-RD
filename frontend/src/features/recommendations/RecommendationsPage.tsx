/**
 * Purpose: AI recommendations — active suggestions per zone with the mandatory
 *          human-approval workflow. Built in a later iteration.
 * Inputs:  none yet.
 * Outputs: Interim roadmap stub.
 */
import { ScreenStub } from '@/components/ui/ScreenStub'

export function RecommendationsPage() {
  return (
    <ScreenStub
      title="Recomendaciones IA"
      summary="Sugerencias operativas por zona, ordenadas por urgencia. La decisión y su ejecución las toma el profesional a cargo."
      modules={[
        'Lista de recomendaciones activas por zona, ordenadas por urgencia',
        'Tarjeta: acción propuesta, justificación, parámetros y barra de confianza del modelo',
        'Leyenda de decisión humana visible en cada tarjeta',
        'Aprobar (con confirmación explícita en diálogo) → POST /api/recomendaciones/{id}/aprobar · Descartar',
        'Historial de recomendaciones aprobadas y descartadas',
      ]}
    />
  )
}
