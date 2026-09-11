/**
 * Purpose: Data hooks for the Riesgos screen — the predio-level risk board
 *          (unified severity ranking), the drought heatmap, recurrence
 *          detection, the per-zone risk drawer detail, and the irrigation
 *          simulator.
 * Inputs:  horizon ('24h' | '7d' | '30d', '7d' | '30d' for the simulator); a
 *          zone code for the zone-scoped hooks; a dose (L/m²) for the
 *          simulator.
 * Outputs: typed query results.
 */
import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import {
  DEMO_PREDIO_ID,
  type Horizonte,
  type MapaSequiaCelda,
  type ReincidenciaZona,
  type RiesgoDetalleZona,
  type RiesgoPredio,
  type SimulacionZona,
} from '@/lib/types'

export function useRiesgoPredio(horizonte: Horizonte, predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['riesgo-predio', predioId, horizonte],
    queryFn: () =>
      apiGet<RiesgoPredio>(`/api/predios/${predioId}/riesgo?horizonte=${horizonte}`),
  })
}

export function useMapaSequia(horizonte: Horizonte, predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['mapa-sequia', predioId, horizonte],
    queryFn: () =>
      apiGet<MapaSequiaCelda[]>(`/api/predios/${predioId}/mapa-sequia?horizonte=${horizonte}`),
  })
}

export function useReincidencia(horizonte: Horizonte, predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['reincidencia', predioId, horizonte],
    queryFn: () =>
      apiGet<ReincidenciaZona[]>(`/api/predios/${predioId}/reincidencia?horizonte=${horizonte}`),
  })
}

export function useRiesgoDetalle(codigo: string | null, horizonte: Horizonte) {
  return useQuery({
    queryKey: ['riesgo-detalle', DEMO_PREDIO_ID, codigo, horizonte],
    queryFn: () =>
      apiGet<RiesgoDetalleZona>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/riesgo-detalle?horizonte=${horizonte}&predio_id=${DEMO_PREDIO_ID}`,
      ),
    enabled: codigo != null,
  })
}

export function useSimulacion(
  codigo: string | null,
  dosisLM2: number,
  horizonte: '7d' | '30d',
) {
  return useQuery({
    queryKey: ['simulacion', DEMO_PREDIO_ID, codigo, dosisLM2, horizonte],
    queryFn: () =>
      apiGet<SimulacionZona>(
        `/api/zonas/${encodeURIComponent(codigo as string)}/simulacion?dosis_l_m2=${dosisLM2}&horizonte=${horizonte}&predio_id=${DEMO_PREDIO_ID}`,
      ),
    enabled: codigo != null,
    // Keep the last curve on screen while a new dose/horizonte resolves, so
    // dragging the simulator's slider reads as the curve following it live
    // instead of flashing to a loading state on every step.
    placeholderData: keepPreviousData,
  })
}
