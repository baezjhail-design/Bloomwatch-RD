/**
 * Purpose: Data hook for the active-provider diagnostic (GET /api/providers).
 *          Used by the demo banner and the sidebar connection plug to say,
 *          honestly, whether the app is on real feeds or the demo data.
 * Inputs:  none.
 * Outputs: { demo_mode, remote, operational } as a TanStack Query result.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'

export interface ProvidersInfo {
  demo_mode: boolean
  remote: string
  operational: string
}

/** True when nothing on screen is a real feed. */
export function isDemoData(info: ProvidersInfo | undefined): boolean {
  if (!info) return false
  return (
    info.demo_mode ||
    info.remote.startsWith('Demo') ||
    info.operational.startsWith('Mock')
  )
}

export function useProviders() {
  return useQuery({
    queryKey: ['providers'],
    queryFn: () => apiGet<ProvidersInfo>('/api/providers'),
    staleTime: 60_000,
  })
}
