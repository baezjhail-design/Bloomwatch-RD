/**
 * Purpose: Data hooks for the Prediction & Irrigation screen — the predio-level
 *          view (48 h risk ranking + scheduled-irrigation calendar) and the
 *          per-zone moisture forecast.
 * Inputs:  predio id; a zone code for the per-zone forecast.
 * Outputs: typed query results.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import { DEMO_PREDIO_ID, type PrediccionPredio, type PrediccionZona } from '@/lib/types'

export function usePrediccionPredio(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['prediccion', predioId],
    queryFn: () => apiGet<PrediccionPredio>(`/api/predios/${predioId}/prediccion`),
  })
}

export function usePrediccionZona(codigo: string | null, predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['prediccion-zona', predioId, codigo],
    queryFn: () =>
      apiGet<PrediccionZona>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/prediccion?predio_id=${predioId}`,
      ),
    enabled: codigo != null,
  })
}
