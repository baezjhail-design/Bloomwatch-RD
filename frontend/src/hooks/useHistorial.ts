/**
 * Purpose: Data hook for the History & Trends screen — one request per filter
 *          change returns every series that screen draws.
 * Inputs:  date range (yyyy-mm-dd strings) and an optional list of zone codes.
 * Outputs: typed TanStack Query result of HistorialPredio.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import { DEMO_PREDIO_ID, type HistorialPredio } from '@/lib/types'

export function useHistorial(
  desde: string,
  hasta: string,
  zonaCodigos: string[],
  predioId: string = DEMO_PREDIO_ID,
) {
  const params = new URLSearchParams()
  if (desde) params.set('desde', new Date(desde).toISOString())
  // include the whole 'hasta' day
  if (hasta) params.set('hasta', new Date(`${hasta}T23:59:59`).toISOString())
  if (zonaCodigos.length > 0) params.set('zona_codigos', zonaCodigos.join(','))

  return useQuery({
    queryKey: ['historial', predioId, desde, hasta, zonaCodigos.join(',')],
    queryFn: () =>
      apiGet<HistorialPredio>(`/api/predios/${predioId}/historial?${params.toString()}`),
    placeholderData: (prev) => prev,
  })
}
