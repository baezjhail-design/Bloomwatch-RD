/**
 * Purpose: Data hooks for the AI Recommendations screen — the active list per
 *          predio, the resolved-history list, one zone's active recommendation
 *          (also used by the Riesgos simulator), and the approve / discard
 *          mutations. Approve is the ONLY call that reaches the external system
 *          and it always carries the approving professional's name.
 * Inputs:  predio id; approve takes { recId, aprobadoPor }.
 * Outputs: typed query / mutation results.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiGet, apiPost } from '@/lib/api'
import {
  type AprobacionResultado,
  DEMO_PREDIO_ID,
  type Recomendacion,
} from '@/lib/types'

export function useRecomendaciones(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['recomendaciones', predioId],
    queryFn: () =>
      apiGet<Recomendacion[]>(`/api/predios/${predioId}/recomendaciones`),
  })
}

export function useZonaRecomendacion(
  codigo: string | null,
  predioId: string = DEMO_PREDIO_ID,
) {
  return useQuery({
    queryKey: ['recomendacion-zona', predioId, codigo],
    queryFn: () =>
      apiGet<Recomendacion>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/recomendacion?predio_id=${predioId}`,
      ),
    enabled: codigo != null,
  })
}

export function useRecomendacionesHistorial() {
  return useQuery({
    queryKey: ['recomendaciones', 'historial'],
    queryFn: () => apiGet<Recomendacion[]>('/api/recomendaciones/historial'),
  })
}

export function useApproveRecomendacion() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ recId, aprobadoPor }: { recId: string; aprobadoPor: string }) =>
      apiPost<AprobacionResultado>(`/api/recomendaciones/${recId}/aprobar`, {
        aprobado_por: aprobadoPor,
      }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['recomendaciones'] })
    },
  })
}

export function useDiscardRecomendacion() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (recId: string) =>
      apiPost<Recomendacion>(`/api/recomendaciones/${recId}/descartar`),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['recomendaciones'] })
    },
  })
}
