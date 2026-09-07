/**
 * Purpose: Data hooks for the SCADA screen — the predio grid, KPIs, a single
 *          zone's detail, the alert list, and the acknowledge mutation. All on
 *          the shared 30 s refetch cadence; the mutation refreshes alerts.
 * Inputs:  predio id (defaults to the demo predio), a zone code for detail.
 * Outputs: typed TanStack Query / mutation results.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiGet, apiPost } from '@/lib/api'
import {
  type Alerta,
  DEMO_PREDIO_ID,
  type PredioKpis,
  type ScadaGrid,
  type ZonaDetalle,
} from '@/lib/types'

export function useScadaGrid(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['scada', predioId],
    queryFn: () => apiGet<ScadaGrid>(`/api/predios/${predioId}/scada`),
  })
}

export function usePredioKpis(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['kpis', predioId],
    queryFn: () => apiGet<PredioKpis>(`/api/predios/${predioId}/kpis`),
  })
}

export function useZonaDetalle(codigo: string | null, predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['zona-detalle', predioId, codigo],
    queryFn: () =>
      apiGet<ZonaDetalle>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/detalle?predio_id=${predioId}`,
      ),
    enabled: codigo != null,
  })
}

export function useAlertas() {
  return useQuery({
    queryKey: ['alertas', 'scada'],
    queryFn: () => apiGet<Alerta[]>('/api/alertas?limit=200'),
  })
}

export function useAcknowledgeAlerta() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (alertaId: string) =>
      apiPost<Alerta>(`/api/alertas/${encodeURIComponent(alertaId)}/reconocer`),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['alertas'] })
    },
  })
}
