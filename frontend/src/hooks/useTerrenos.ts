/**
 * Purpose: Data hooks for the Satellite view — the registered-parcel list, the
 *          environment reading for a drawn polygon, and parcel registration.
 * Inputs:  polygon rings as [[lon, lat], ...]; a name + crop to register.
 * Outputs: typed query / mutation results.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiGet, apiPost } from '@/lib/api'
import type { AmbienteTerreno, TerrenoRegistrado } from '@/lib/types'

export type Ring = [number, number][]

export function useTerrenos() {
  return useQuery({
    queryKey: ['terrenos'],
    queryFn: () => apiGet<TerrenoRegistrado[]>('/api/terrenos'),
  })
}

export function useComputeAmbiente() {
  return useMutation({
    mutationFn: (poligono: Ring) =>
      apiPost<AmbienteTerreno>('/api/terrenos/ambiente', { poligono }),
  })
}

export function useRegisterTerreno() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: { nombre: string; cultivo: string; poligono: Ring }) =>
      apiPost<TerrenoRegistrado>('/api/terrenos', body),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ['terrenos'] })
    },
  })
}
