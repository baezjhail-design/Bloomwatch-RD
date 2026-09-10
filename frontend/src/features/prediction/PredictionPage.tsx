/**
 * Purpose: Prediction & Irrigation — how the crop will trend over the horizon
 *          you pick. A sticky control fixes the horizon and the zone for every
 *          card; a bento grid leads with the projection hero (with vs without
 *          the recommendation), then phenology, model precision, the anomaly
 *          explainer, the risk trajectory and per-zone confidence.
 * Inputs:  usePrediccionPredio (the risk ranking drives the zone list + default);
 *          each card owns its own per-zone query.
 * Outputs: The Prediction & Irrigation screen.
 */
import '@/lib/chartSetup'

import { useState } from 'react'
import { motion, useReducedMotion } from 'framer-motion'

import { QueryState } from '@/components/ui/QueryState'
import { usePrediccionPredio } from '@/hooks/usePrediccion'

import { AnomalyExplainerCard } from './AnomalyExplainerCard'
import { ConfidenceHeatmapCard } from './ConfidenceHeatmapCard'
import { HorizonControl } from './HorizonControl'
import { ModelPrecisionCard } from './ModelPrecisionCard'
import { PhenologyTimelineCard } from './PhenologyTimelineCard'
import { ProjectionHeroCard } from './ProjectionHeroCard'
import { RiskTrajectoryCard } from './RiskTrajectoryCard'
import { YieldEstimateCard } from './YieldEstimateCard'

type Horizonte = 7 | 30 | 60 | 90

export function PredictionPage() {
  const predio = usePrediccionPredio()
  const ranking = predio.data?.ranking_riesgo_48h ?? []

  const [zonaPicked, setZonaPicked] = useState<string | null>(null)
  const [horizonte, setHorizonte] = useState<Horizonte>(30)
  const zona = zonaPicked ?? ranking[0]?.zona_codigo ?? null

  const reduce = useReducedMotion()
  const gridVariants = {
    hidden: {},
    show: { transition: { staggerChildren: reduce ? 0 : 0.05 } },
  }
  const itemVariants = reduce
    ? { hidden: {}, show: {} }
    : {
        hidden: { opacity: 0, y: 8 },
        show: {
          opacity: 1,
          y: 0,
          transition: { duration: 0.3, ease: [0.22, 0.61, 0.36, 1] as const },
        },
      }

  return (
    <div className="flex flex-col gap-3.5">
      <HorizonControl
        horizonte={horizonte}
        onHorizonte={setHorizonte}
        zona={zona}
        onZona={setZonaPicked}
        zonas={ranking.map((r) => r.zona_codigo)}
        disabled={ranking.length === 0}
      />

      <QueryState isLoading={predio.isLoading} error={predio.error}>
        <motion.div
          variants={gridVariants}
          initial="hidden"
          animate="show"
          className="grid grid-cols-1 items-start gap-3.5 lg:grid-cols-12"
        >
          <motion.div variants={itemVariants} className="lg:col-span-8 lg:row-span-2">
            {zona && <ProjectionHeroCard codigo={zona} horizonteDias={horizonte} />}
          </motion.div>
          <motion.div variants={itemVariants} className="lg:col-span-4">
            {zona && <YieldEstimateCard codigo={zona} />}
          </motion.div>
          <motion.div variants={itemVariants} className="lg:col-span-4">
            {zona && <ModelPrecisionCard codigo={zona} />}
          </motion.div>

          <motion.div variants={itemVariants} className="lg:col-span-12">
            {zona && <PhenologyTimelineCard codigo={zona} />}
          </motion.div>

          <motion.div variants={itemVariants} className="lg:col-span-7">
            {zona && <AnomalyExplainerCard codigo={zona} />}
          </motion.div>
          <motion.div variants={itemVariants} className="lg:col-span-5">
            <RiskTrajectoryCard rows={ranking} selected={zona} onSelect={setZonaPicked} />
          </motion.div>

          <motion.div variants={itemVariants} className="lg:col-span-12">
            <ConfidenceHeatmapCard
              rows={ranking}
              selected={zona}
              onSelect={setZonaPicked}
            />
          </motion.div>
        </motion.div>
      </QueryState>
    </div>
  )
}
