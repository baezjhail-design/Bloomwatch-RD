/**
 * Purpose: Data hooks for the Prediction & Irrigation screen — the predio-level
 *          view (48 h risk ranking + scheduled-irrigation calendar), the
 *          per-zone moisture forecast, and the redesign's horizon layer:
 *          multi-day health projection, phenology timeline, model precision.
 * Inputs:  predio id; a zone code (+ horizon / window in days) per hook.
 * Outputs: typed query results.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import {
  type ConfianzaZonaRow,
  DEMO_PREDIO_ID,
  type FenologiaZona,
  type PrecisionHistorica,
  type PrediccionPredio,
  type PrediccionZona,
  type ProyeccionZona,
} from '@/lib/types'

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

export function useProyeccionZona(codigo: string | null, horizonteDias: number) {
  return useQuery({
    queryKey: ['proyeccion-zona', DEMO_PREDIO_ID, codigo, horizonteDias],
    queryFn: () =>
      apiGet<ProyeccionZona>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/proyeccion?horizonte_dias=${horizonteDias}&predio_id=${DEMO_PREDIO_ID}`,
      ),
    enabled: codigo != null,
  })
}

export function useConfianzaProyeccion(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['confianza-proyeccion', predioId],
    queryFn: () =>
      apiGet<ConfianzaZonaRow[]>(
        `/api/predios/${predioId}/confianza-proyeccion`,
      ),
  })
}

export function useFenologiaZona(codigo: string | null) {
  return useQuery({
    queryKey: ['fenologia-zona', DEMO_PREDIO_ID, codigo],
    queryFn: () =>
      apiGet<FenologiaZona>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/fenologia?predio_id=${DEMO_PREDIO_ID}`,
      ),
    enabled: codigo != null,
  })
}

export function usePrecisionHistorica(codigo: string | null, dias: number = 14) {
  return useQuery({
    queryKey: ['precision-historica', DEMO_PREDIO_ID, codigo, dias],
    queryFn: () =>
      apiGet<PrecisionHistorica>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/precision-historica?dias=${dias}&predio_id=${DEMO_PREDIO_ID}`,
      ),
    enabled: codigo != null,
  })
}
