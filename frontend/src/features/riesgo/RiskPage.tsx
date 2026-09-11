/**
 * Purpose: Riesgos — the single visual guide to which zones need attention
 *          first, whether a problem is a one-off or a pattern, and what a
 *          candidate irrigation dose would do given the rain forecast. Bento
 *          orchestrator: KPI header, the unified risk board (+ drought
 *          heatmap), recurrence, and the simulator, all driven by one horizon
 *          and one "open zone" criterion — no card picks its own zone except
 *          the simulator's own selector, which still starts from the board.
 * Inputs:  none (reads the demo predio).
 * Outputs: The Riesgos screen.
 */
import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'

import type { Horizonte } from '@/lib/types'
import { useRiesgoPredio, useReincidencia } from '@/hooks/useRiesgo'

import { RiskHorizonControl } from './RiskHorizonControl'
import { RiskKpiHeader } from './RiskKpiHeader'
import { UnifiedRiskBoard } from './UnifiedRiskBoard'
import { RecurrenceCard } from './RecurrenceCard'
import { SimulatorCard } from './SimulatorCard'
import { ZoneRiskDrawer } from './ZoneRiskDrawer'

const container = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.06 } },
}

const item = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.32, ease: [0.22, 0.61, 0.36, 1] as const } },
}

export function RiskPage() {
  const [horizonte, setHorizonte] = useState<Horizonte>('7d')
  const [zonaAbierta, setZonaAbierta] = useState<string | null>(null)
  const [zonaSimulada, setZonaSimulada] = useState<string | null>(null)
  const navigate = useNavigate()

  const predio = useRiesgoPredio(horizonte)
  const reincidencia = useReincidencia(horizonte)
  const rows = predio.data?.zonas ?? []
  const zonas = rows.map((r) => r.zona_codigo)

  // Default the simulated zone to the worst-ranked one once the board loads;
  // never override a zone the operator already picked.
  useEffect(() => {
    if (zonaSimulada == null && zonas.length > 0) setZonaSimulada(zonas[0])
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [zonas.length])

  function handleSelectZona(codigo: string) {
    setZonaAbierta(codigo)
    setZonaSimulada(codigo)
  }

  function handleVerRecomendacion() {
    navigate('/recomendaciones')
  }

  return (
    <div className="flex flex-col gap-3.5">
      <RiskHorizonControl horizonte={horizonte} onHorizonte={setHorizonte} />

      <motion.div
        variants={container}
        initial="hidden"
        animate="visible"
        className="grid items-start gap-3.5 lg:grid-cols-12"
      >
        <motion.div variants={item} className="lg:col-span-12">
          <RiskKpiHeader kpis={predio.data?.kpis} isLoading={predio.isLoading} error={predio.error} />
        </motion.div>

        <motion.div variants={item} className="lg:col-span-12">
          <UnifiedRiskBoard
            rows={rows}
            isLoading={predio.isLoading}
            error={predio.error}
            horizonte={horizonte}
            selected={zonaAbierta ?? zonaSimulada}
            onSelect={handleSelectZona}
          />
        </motion.div>

        <motion.div variants={item} className="lg:col-span-7">
          <RecurrenceCard
            reincidencias={reincidencia.data ?? []}
            isLoading={reincidencia.isLoading}
            error={reincidencia.error}
            onVerRecomendacion={handleVerRecomendacion}
          />
        </motion.div>

        <motion.div variants={item} className="lg:col-span-5">
          <SimulatorCard
            zonas={zonas}
            zona={zonaSimulada}
            onZona={setZonaSimulada}
            horizonte={horizonte}
          />
        </motion.div>
      </motion.div>

      <ZoneRiskDrawer
        codigo={zonaAbierta}
        horizonte={horizonte}
        onClose={() => setZonaAbierta(null)}
      />
    </div>
  )
}
