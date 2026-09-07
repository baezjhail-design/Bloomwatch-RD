/**
 * Purpose: Soil-moisture forecast for one zone at 6/12/24 h, with the model's
 *          confidence interval drawn as a shaded band that widens with the
 *          horizon. Point 0 ("ahora") is the zone's current reading.
 * Inputs:  the zone code, its PrediccionZona forecast, and the current moisture.
 * Outputs: A glass panel with a Chart.js line + band.
 */
import { Line } from 'react-chartjs-2'

import { Panel } from '@/components/ui/Panel'
import { QueryState } from '@/components/ui/QueryState'
import { baseOptions, baseScale } from '@/lib/chartSetup'
import { num } from '@/lib/format'
import type { PrediccionZona } from '@/lib/types'

interface MoistureForecastChartProps {
  codigo: string
  prediccion: PrediccionZona | undefined
  humedadActual: number | null
  isLoading: boolean
  error: unknown
}

export function MoistureForecastChart({
  codigo,
  prediccion,
  humedadActual,
  isLoading,
  error,
}: MoistureForecastChartProps) {
  const puntos = prediccion?.humedad_suelo_pct ?? []
  const labels = ['ahora', ...puntos.map((p) => `+${p.horizonte}`)]
  const valor = [humedadActual, ...puntos.map((p) => p.valor)]
  const minimo = [humedadActual, ...puntos.map((p) => p.minimo)]
  const maximo = [humedadActual, ...puntos.map((p) => p.maximo)]

  const data = {
    labels,
    datasets: [
      {
        label: 'Máximo',
        data: maximo,
        borderColor: 'transparent',
        pointRadius: 0,
        fill: '+1',
        backgroundColor: 'rgba(47,93,134,0.12)',
      },
      {
        label: 'Mínimo',
        data: minimo,
        borderColor: 'transparent',
        pointRadius: 0,
        fill: false,
      },
      {
        label: 'Humedad prevista (%)',
        data: valor,
        borderColor: '#2f5d86',
        borderWidth: 2,
        pointRadius: 3,
        pointBackgroundColor: '#2f5d86',
        tension: 0.3,
      },
    ],
  }

  const options = baseOptions({
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx: { dataIndex: number }) => {
            if (ctx.dataIndex === 0) return `Ahora: ${num(humedadActual ?? 0)}%`
            const p = puntos[ctx.dataIndex - 1]
            return p
              ? `${num(p.valor ?? 0)}%  (${num(p.minimo ?? 0)}–${num(p.maximo ?? 0)}%, conf. ${num(
                  p.confianza * 100,
                )}%)`
              : ''
          },
        },
      },
    },
    scales: {
      x: baseScale({ grid: { display: false } }),
      y: baseScale({ beginAtZero: true, grace: '12%' }),
    },
  })

  return (
    <Panel index="01" title={`Forecast de humedad · Zona ${codigo}`}>
      <QueryState isLoading={isLoading} error={error} isEmpty={puntos.length === 0}>
        <div className="h-[280px]">
          <Line data={data} options={options} />
        </div>
        <p className="mt-2 text-[11px] text-ink-3">
          Banda sombreada = intervalo de confianza del modelo; se ensancha con el
          horizonte.
        </p>
      </QueryState>
    </Panel>
  )
}
