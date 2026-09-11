/**
 * Purpose: Data hooks for the Monitoreo de cultivos screen — the predio-level
 *          device fleet (battery, signal, online status) and the per-device
 *          detail drawer (config, latest sensor reading, history, crop
 *          context).
 * Inputs:  a predio id (defaults to the demo predio); a device id for the
 *          device-scoped hook; a history window in days for the detail hook.
 * Outputs: typed query results.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import { DEMO_PREDIO_ID, type DispositivoDetalle, type FlotaDispositivos } from '@/lib/types'

export function useFlotaDispositivos(predioId: string = DEMO_PREDIO_ID) {
  return useQuery({
    queryKey: ['flota-dispositivos', predioId],
    queryFn: () => apiGet<FlotaDispositivos>(`/api/predios/${predioId}/dispositivos`),
  })
}

export function useDispositivoDetalle(
  deviceId: string | null,
  predioId: string = DEMO_PREDIO_ID,
  dias: number = 14,
) {
  return useQuery({
    queryKey: ['dispositivo-detalle', deviceId, predioId, dias],
    queryFn: () =>
      apiGet<DispositivoDetalle>(
        `/api/dispositivos/${encodeURIComponent(deviceId as string)}/detalle?predio_id=${predioId}&dias=${dias}`,
      ),
    enabled: deviceId != null,
  })
}
