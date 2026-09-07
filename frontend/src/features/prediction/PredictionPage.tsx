/**
 * Purpose: Prediction & Irrigation — what the next hours look like and which
 *          zones to watch. A per-zone moisture forecast with its confidence
 *          band, the 48 h critical-risk ranking across all zones, and the
 *          external system's scheduled-irrigation calendar.
 * Inputs:  usePrediccionPredio (ranking + calendar) and usePrediccionZona
 *          (selected zone's moisture forecast).
 * Outputs: The Prediction & Irrigation screen.
 */
import '@/lib/chartSetup'

import { useState } from 'react'

import { QueryState } from '@/components/ui/QueryState'
import { usePrediccionPredio, usePrediccionZona } from '@/hooks/usePrediccion'

import { IrrigationCalendar } from './IrrigationCalendar'
import { MoistureForecastChart } from './MoistureForecastChart'
import { RiskRanking } from './RiskRanking'

export function PredictionPage() {
  const predio = usePrediccionPredio()
  const [picked, setPicked] = useState<string | null>(null)

  const ranking = predio.data?.ranking_riesgo_48h ?? []
  const selected = picked ?? ranking[0]?.zona_codigo ?? null
  const currentRow = ranking.find((r) => r.zona_codigo === selected)

  const zona = usePrediccionZona(selected)

  return (
    <div className="flex flex-col gap-3.5">
      <QueryState isLoading={predio.isLoading} error={predio.error}>
        <div className="grid items-start gap-3.5 lg:grid-cols-2">
          {selected && (
            <MoistureForecastChart
              codigo={selected}
              prediccion={zona.data}
              humedadActual={currentRow?.humedad_actual_pct ?? null}
              isLoading={zona.isLoading}
              error={zona.error}
            />
          )}
          <RiskRanking rows={ranking} selected={selected} onSelect={setPicked} />
        </div>

        <IrrigationCalendar
          dias={predio.data?.riego_programado ?? []}
          isLoading={predio.isLoading}
          error={predio.error}
        />
      </QueryState>
    </div>
  )
}
