/**
 * Purpose: Data hooks for the satellite view's layer switcher and time-compare
 *          tool: the NASA GIBS tile-layer templates and the Sentinel-2
 *          acquisition dates for a viewport.
 * Inputs:  an optional bbox string for the captures.
 * Outputs: typed TanStack Query results.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import type { CapturaSatelital, TileLayer } from '@/lib/types'

export function useTileLayers() {
  return useQuery({
    queryKey: ['mapa', 'tiles'],
    queryFn: () => apiGet<{ layers: TileLayer[] }>('/api/mapa/tiles'),
    staleTime: 60 * 60_000, // static config, rarely changes
  })
}

export function useCapturas(bbox: string | null) {
  return useQuery({
    queryKey: ['mapa', 'capturas', bbox ?? 'default'],
    queryFn: () =>
      apiGet<{ bbox: number[]; capturas: CapturaSatelital[] }>(
        `/api/mapa/capturas${bbox ? `?bbox=${encodeURIComponent(bbox)}` : ''}`,
      ),
    placeholderData: (prev) => prev,
  })
}
