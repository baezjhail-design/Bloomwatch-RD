/**
 * Purpose: AI Recommendations — the active suggestions per zone, ordered by
 *          urgency, each resolved by a professional: approve (explicit dialog →
 *          the external system) or discard. Below, the log of what was resolved.
 * Inputs:  useRecomendaciones + useScadaGrid (for per-zone state → urgency),
 *          approve / discard mutations.
 * Outputs: The AI Recommendations screen.
 */
import { useMemo, useState } from 'react'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import type { Estado } from '@/components/ui/StatusChip'
import {
  useApproveRecomendacion,
  useDiscardRecomendacion,
  useRecomendaciones,
} from '@/hooks/useRecomendaciones'
import { useScadaGrid } from '@/hooks/useScada'
import type { Recomendacion } from '@/lib/types'

import { ApproveDialog } from './ApproveDialog'
import { RecommendationCard } from './RecommendationCard'
import { ResolvedHistory } from './ResolvedHistory'

const URGENCY: Record<Estado, number> = { critico: 0, atencion: 1, optimo: 2 }

export function RecommendationsPage() {
  const recs = useRecomendaciones()
  const grid = useScadaGrid()
  const approve = useApproveRecomendacion()
  const discard = useDiscardRecomendacion()

  const [resueltas, setResueltas] = useState<Set<string>>(new Set())
  const [approving, setApproving] = useState<Recomendacion | null>(null)

  const estadoByZona = useMemo(() => {
    const map = new Map<string, Estado>()
    for (const z of grid.data?.zonas ?? []) map.set(z.estado.zona_id, z.estado.estado)
    return map
  }, [grid.data])

  const { activas, mantener } = useMemo(() => {
    const all = recs.data ?? []
    const actionable = all.filter(
      (r) => r.parametros?.tipo !== 'mantener' && !resueltas.has(r.zona_id),
    )
    actionable.sort((a, b) => {
      const ua = URGENCY[estadoByZona.get(a.zona_id) ?? 'optimo']
      const ub = URGENCY[estadoByZona.get(b.zona_id) ?? 'optimo']
      return ua - ub || b.confianza - a.confianza
    })
    return {
      activas: actionable,
      mantener: all.filter((r) => r.parametros?.tipo === 'mantener').length,
    }
  }, [recs.data, resueltas, estadoByZona])

  function handleDiscard(rec: Recomendacion) {
    discard.mutate(rec.id, {
      onSuccess: () => setResueltas((s) => new Set(s).add(rec.zona_id)),
    })
  }

  return (
    <div className="flex flex-col gap-3.5">
      <QueryState
        isLoading={recs.isLoading}
        error={recs.error}
        isEmpty={!!recs.data && activas.length === 0}
        emptyLabel="No hay recomendaciones activas. Todas las zonas están dentro de parámetros o ya fueron resueltas."
      >
        <div className="grid gap-3.5 xl:grid-cols-2">
          {activas.map((rec) => (
            <RecommendationCard
              key={rec.id}
              rec={rec}
              estado={estadoByZona.get(rec.zona_id)}
              onApprove={() => {
                approve.reset()
                setApproving(rec)
              }}
              onDiscard={() => handleDiscard(rec)}
              disabled={discard.isPending || approve.isPending}
            />
          ))}
        </div>
      </QueryState>

      {mantener > 0 && (
        <Panel index="·" title="Sin acción recomendada">
          <p className="text-[12px] text-ink-3">
            {mantener} zona{mantener === 1 ? '' : 's'} dentro de parámetros: el modelo
            sugiere mantener la pauta de riego actual, sin cambios.
          </p>
        </Panel>
      )}

      <ResolvedHistory />

      <ApproveDialog
        key={approving?.id ?? 'none'}
        rec={approving}
        onClose={() => setApproving(null)}
        onApproved={(zonaId) => setResueltas((s) => new Set(s).add(zonaId))}
        approve={approve}
      />
    </div>
  )
}
