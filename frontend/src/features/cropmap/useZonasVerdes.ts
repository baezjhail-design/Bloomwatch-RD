/**
 * Purpose: Data hook for the crop map — candidate green zones inside the current
 *          map viewport. Refetches when the bounding box changes (the map is
 *          panned or zoomed).
 * Inputs:  a bbox string "min_lon,min_lat,max_lon,max_lat" or null.
 * Outputs: typed TanStack Query result of ZonasVerdesResponse.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import type { ZonasVerdesResponse } from '@/lib/types'

export function useZonasVerdes(bbox: string | null) {
  return useQuery({
    queryKey: ['mapa', 'zonas-verdes', bbox ?? 'default'],
    queryFn: () =>
      apiGet<ZonasVerdesResponse>(
        `/api/mapa/zonas-verdes${bbox ? `?bbox=${encodeURIComponent(bbox)}` : ''}`,
      ),
    placeholderData: (prev) => prev,
  })
}
