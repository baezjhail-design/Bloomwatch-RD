/**
 * Purpose: Data hooks for the Configuration screen — the snapshot (predio,
 *          devices, providers) and the provider-selection mutation.
 * Inputs:  feed + provider id for a change.
 * Outputs: typed query / mutation results.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiGet, apiPut } from '@/lib/api'
import type { ConfiguracionSnapshot, ProviderOpcion } from '@/lib/types'

export function useConfiguracion() {
  return useQuery({
    queryKey: ['configuracion'],
    queryFn: () => apiGet<ConfiguracionSnapshot>('/api/configuracion'),
  })
}

export function useSetProvider() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ feed, providerId }: { feed: string; providerId: string }) =>
      apiPut<ProviderOpcion>('/api/configuracion/provider', {
        feed,
        provider_id: providerId,
      }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['configuracion'] })
    },
  })
}
