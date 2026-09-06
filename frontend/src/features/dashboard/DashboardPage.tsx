/**
 * Purpose: Dashboard — the product's front door. One glance answers "is the farm
 *          OK, and if not, where?". A bento of glass panels over the blueprint
 *          grid: overall health, zone-state distribution, sensor coverage,
 *          recent alerts, and pending recommendations.
 * Inputs:  GET /api/predios/{id}/kpis, /scada, /api/alertas,
 *          /api/predios/{id}/recomendaciones (TanStack Query, 30 s refetch).
 * Outputs: The dashboard screen.
 */
import { useQuery } from '@tanstack/react-query'

import { apiGet } from '@/lib/api'
import {
  type Alerta,
  DEMO_PREDIO_ID,
  type PredioKpis,
  type Recomendacion,
  type ScadaGrid,
} from '@/lib/types'

import { AlertsCard } from './cards/AlertsCard'
import { CoverageCard } from './cards/CoverageCard'
import { HealthHeroCard } from './cards/HealthHeroCard'
import { RecommendationsCard } from './cards/RecommendationsCard'
import { ZoneStatusCard } from './cards/ZoneStatusCard'

export function DashboardPage() {
  const kpis = useQuery({
    queryKey: ['kpis', DEMO_PREDIO_ID],
    queryFn: () => apiGet<PredioKpis>(`/api/predios/${DEMO_PREDIO_ID}/kpis`),
  })
  const grid = useQuery({
    queryKey: ['scada', DEMO_PREDIO_ID],
    queryFn: () => apiGet<ScadaGrid>(`/api/predios/${DEMO_PREDIO_ID}/scada`),
  })
  const alertas = useQuery({
    queryKey: ['alertas', 'dashboard'],
    queryFn: () => apiGet<Alerta[]>('/api/alertas?limit=200'),
  })
  const recomendaciones = useQuery({
    queryKey: ['recomendaciones', DEMO_PREDIO_ID],
    queryFn: () =>
      apiGet<Recomendacion[]>(`/api/predios/${DEMO_PREDIO_ID}/recomendaciones`),
  })

  return (
    <div className="grid grid-cols-12 gap-3.5 max-[1180px]:grid-cols-6 max-[720px]:grid-cols-1">
      <HealthHeroCard
        className="col-span-5 row-span-2 max-[1180px]:col-span-6 max-[720px]:col-span-1"
        kpis={kpis.data}
        isLoading={kpis.isLoading}
        error={kpis.error}
      />
      <ZoneStatusCard
        className="col-span-4 max-[1180px]:col-span-3 max-[720px]:col-span-1"
        grid={grid.data}
        isLoading={grid.isLoading}
        error={grid.error}
      />
      <CoverageCard
        className="col-span-3 max-[1180px]:col-span-3 max-[720px]:col-span-1"
        grid={grid.data}
        kpis={kpis.data}
        isLoading={grid.isLoading || kpis.isLoading}
        error={grid.error ?? kpis.error}
      />
      <AlertsCard
        className="col-span-7 max-[1180px]:col-span-6 max-[720px]:col-span-1"
        alertas={alertas.data}
        isLoading={alertas.isLoading}
        error={alertas.error}
      />
      <RecommendationsCard
        className="col-span-12 max-[1180px]:col-span-6 max-[720px]:col-span-1"
        recomendaciones={recomendaciones.data}
        isLoading={recomendaciones.isLoading}
        error={recomendaciones.error}
      />
    </div>
  )
}
