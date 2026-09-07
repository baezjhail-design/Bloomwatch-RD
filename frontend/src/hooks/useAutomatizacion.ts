/**
 * Purpose: Data hooks for the Automation screen — the rule catalogue + per-crop
 *          thresholds, and the mutations to toggle a rule, edit a crop's
 *          thresholds, or reset them. Editing thresholds changes what the whole
 *          analysis engine treats as normal, so mutations invalidate the SCADA,
 *          alert and recommendation queries too.
 * Inputs:  rule id + activa; crop name + partial threshold patch.
 * Outputs: typed query / mutation results.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiGet, apiPost, apiPut } from '@/lib/api'
import type {
  AutomatizacionConfig,
  ReglaAutomatizacion,
  UmbralesCultivo,
} from '@/lib/types'

function invalidateEngine(client: ReturnType<typeof useQueryClient>) {
  for (const key of ['automatizacion', 'scada', 'kpis', 'alertas', 'recomendaciones', 'prediccion']) {
    void client.invalidateQueries({ queryKey: [key] })
  }
}

export function useAutomatizacion() {
  return useQuery({
    queryKey: ['automatizacion'],
    queryFn: () => apiGet<AutomatizacionConfig>('/api/automatizacion'),
  })
}

export function useToggleRegla() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ ruleId, activa }: { ruleId: string; activa: boolean }) =>
      apiPost<ReglaAutomatizacion>(`/api/automatizacion/reglas/${ruleId}`, { activa }),
    onSuccess: () => invalidateEngine(client),
  })
}

export function useUpdateUmbrales() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ cultivo, patch }: { cultivo: string; patch: Record<string, number> }) =>
      apiPut<UmbralesCultivo>(`/api/automatizacion/umbrales/${cultivo}`, patch),
    onSuccess: () => invalidateEngine(client),
  })
}

export function useResetUmbrales() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (cultivo: string) =>
      apiPost<UmbralesCultivo>(`/api/automatizacion/umbrales/${cultivo}/reset`),
    onSuccess: () => invalidateEngine(client),
  })
}
